import json
import threading
import time

import rclpy
from rclpy.callback_groups import ReentrantCallbackGroup
from rclpy.executors import MultiThreadedExecutor
from rclpy.node import Node
from std_msgs.msg import Bool, String
import tkinter as tk

from automate_plc import AutomateConvoyeur, PLC_IP, PLC_PORT
from montrac_logique import SupervisionMontrac, TRONCONS
from ihm_montrac import SynoptiqueMontracIHM
from montrac_interfaces.srv import EnvoyerNavette


# Mapping Capteurs -> Topics ROS 2 (conforme a la documentation)
TOPICS_CAPTEURS_BOOL = {
    "PS1":  "/conveyor/ps1",
    "PS2":  "/conveyor/ps2",
    "PS3":  "/conveyor/ps3",
    "PS4":  "/conveyor/ps4",
    "PS5":  "/conveyor/ps5",
    "PS20": "/conveyor/ps20",
    "PS21": "/conveyor/ps21",
    "PS22": "/conveyor/ps22",
    "PS23": "/conveyor/ps23",
    "PS24": "/conveyor/ps24",
    "CP1":  "/conveyor/cp1",
    "CP2":  "/conveyor/cp2",
    "CP9":  "/conveyor/cp9",
    "CP10": "/conveyor/cp10",
    "CPI1": "/conveyor/cpi1",
    "CPI2": "/conveyor/cpi2",
    "CPI7": "/conveyor/cpi7",
    "CPI8": "/conveyor/cpi8",
    # Retours de position aiguillages DiD / DiG
    "D1D":  "/conveyor/a1/right",
    "D1G":  "/conveyor/a1/left",
    "D2D":  "/conveyor/a2/right",
    "D2G":  "/conveyor/a2/left",
    "D11D": "/conveyor/a11/right",
    "D11G": "/conveyor/a11/left",
    "D12D": "/conveyor/a12/right",
    "D12G": "/conveyor/a12/left",
}


class MontracRosNode(Node):
    def __init__(self, supervision: SupervisionMontrac):
        super().__init__("montrac_supervision_node")
        self.ctrl = supervision
        self.cb_group = ReentrantCallbackGroup()

        # 1. Publishers Bool pour chaque capteur et fin de course aiguillage
        self.pub_capteurs = {
            cap: self.create_publisher(Bool, topic, 10)
            for cap, topic in TOPICS_CAPTEURS_BOOL.items()
        }

        # 2. Publishers JSON pour la liste des troncons et la position des navettes
        self.pub_troncons = self.create_publisher(String, "/conveyor/troncons", 10)
        self.pub_navettes = self.create_publisher(String, "/conveyor/navettes", 10)

        # 3. Subscribers de commande par topic
        self.sub_appel = self.create_subscription(
            String,
            "/conveyor/cmd/appel_navette",
            self._cb_topic_appel_navette,
            10,
            callback_group=self.cb_group,
        )
        self.sub_liberer = self.create_subscription(
            String,
            "/conveyor/cmd/liberer_navette",
            self._cb_topic_liberer_navette,
            10,
            callback_group=self.cb_group,
        )

        # 4. Service ROS 2 avec confirmation d'arrivee (true / false)
        self.srv_envoyer = self.create_service(
            EnvoyerNavette,
            "/conveyor/envoyer_navette",
            self._cb_service_envoyer_navette,
            callback_group=self.cb_group,
        )

        # Timer de publication a 10 Hz (0.1 s)
        self.timer = self.create_timer(0.1, self._publier_etats, callback_group=self.cb_group)
        self.get_logger().info("Noeud ROS 2 Montrac demarre (topics + service /conveyor/envoyer_navette)")

    def _publier_etats(self):
        snap = self.ctrl.get_snapshot_etat()
        capteurs = snap["capteurs"]
        navettes = snap["navettes"]

        # Publication des topics Bool individuels
        for cap, pub in self.pub_capteurs.items():
            msg = Bool()
            msg.data = bool(capteurs.get(cap, 0) == 1)
            pub.publish(msg)

        # Publication de la liste des troncons et de leur occupation
        occupation_troncons = {tr: None for tr in TRONCONS}
        for nid, nav in navettes.items():
            occupation_troncons[nav.troncon] = nid

        msg_troncons = String()
        msg_troncons.data = json.dumps({
            "troncons": TRONCONS,
            "occupation": occupation_troncons,
        })
        self.pub_troncons.publish(msg_troncons)

        # Publication des positions et etats des navettes
        etat_navettes = [
            {
                "nav_id": nav.nav_id,
                "troncon": nav.troncon,
                "capteur": nav.capteur,
                "cible": nav.cible,
                "arrivee": nav.en_attente_livraison,
                "decision": nav.decision_txt,
            }
            for nav in navettes.values()
        ]
        msg_navettes = String()
        msg_navettes.data = json.dumps({
            "count": len(etat_navettes),
            "navettes": etat_navettes,
        })
        self.pub_navettes.publish(msg_navettes)

    def _cb_topic_appel_navette(self, msg: String):
        """
        Accepte soit 'T2_P2', soit '{"nav_id": "NAV_1", "cible": "T2_P2"}'.
        """
        contenu = msg.data.strip()
        nav_id = None
        cible = contenu

        if contenu.startswith("{"):
            try:
                payload = json.loads(contenu)
                cible = payload.get("cible", "")
                nav_id = payload.get("nav_id")
            except json.JSONDecodeError:
                self.get_logger().error(f"JSON invalide sur /conveyor/cmd/appel_navette : {contenu}")
                return

        ok, nav_utilisee, info = self.ctrl.appeler_navette(cible=cible, nav_id=nav_id)
        if ok:
            self.get_logger().info(f"[TOPIC APPEL] {info}")
        else:
            self.get_logger().warning(f"[TOPIC APPEL ECHEC] {info}")

    def _cb_topic_liberer_navette(self, msg: String):
        nav_id = msg.data.strip()
        ok, info = self.ctrl.liberer_navette(nav_id)
        self.get_logger().info(f"[TOPIC LIBERER] {info}")

    def _cb_service_envoyer_navette(self, request, response):
        """
        Envoie une navette vers request.cible et attend qu'elle atteigne la destination.
        Retourne response.success = True si arrivee confirmee, False en cas d'erreur ou timeout.
        """
        cible = request.cible.strip()
        nav_demande = request.nav_id.strip() if request.nav_id else None
        timeout_s = float(request.timeout_s) if request.timeout_s > 0.0 else 30.0

        ok, nav_id, info = self.ctrl.appeler_navette(cible=cible, nav_id=nav_demande)
        response.nav_id_utilise = nav_id

        if not ok:
            response.success = False
            response.message = info
            self.get_logger().warning(f"[SERVICE] Echec lancement : {info}")
            return response

        self.get_logger().info(f"[SERVICE] {nav_id} en route vers {cible} (timeout={timeout_s}s)...")
        debut = time.monotonic()

        while (time.monotonic() - debut) < timeout_s and rclpy.ok():
            snap = self.ctrl.get_snapshot_etat()
            nav = snap["navettes"].get(nav_id)

            if nav is None:
                response.success = False
                response.message = f"{nav_id} retiree ou perdue pendant le trajet"
                return response

            # Si une autre commande a modifie la cible en cours de route
            if nav.cible != cible:
                response.success = False
                response.message = f"Trajet interrompu : nouvelle cible {nav.cible}"
                return response

            # Verification d'arrivee a destination
            if nav.troncon == cible and nav.en_attente_livraison:
                response.success = True
                response.message = f"{nav_id} arrivee a destination sur {cible} (capteur {nav.capteur})"
                self.get_logger().info(f"[SERVICE] {response.message}")
                return response

            time.sleep(0.1)

        response.success = False
        response.message = f"Timeout ({timeout_s}s) : {nav_id} n'a pas atteint {cible}"
        self.get_logger().error(f"[SERVICE] {response.message}")
        return response


def main():
    # 1. Connexion automate + demarrage logique Montrac
    plc = AutomateConvoyeur(ip=PLC_IP, port=PLC_PORT)
    plc.connect()

    supervision = SupervisionMontrac(plc)
    supervision.demarrer()

    # 2. Initialisation ROS 2 dans un thread separe
    rclpy.init()
    node = MontracRosNode(supervision)
    executor = MultiThreadedExecutor()
    executor.add_node(node)

    ros_thread = threading.Thread(target=executor.spin, daemon=True)
    ros_thread.start()

    # 3. Ouverture de l'interface graphique Tkinter (thread principal)
    root = tk.Tk()
    app = SynoptiqueMontracIHM(root, supervision)

    def on_closing():
        app.fermer()
        executor.shutdown()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()

    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()