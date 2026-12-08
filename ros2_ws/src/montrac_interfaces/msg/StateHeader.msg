# Horodatage de la dernière observation, jamais rafraîchi pour masquer une panne.
uint8 SOURCE_UNKNOWN=0
uint8 REAL=1
uint8 FAKE=2
uint8 GAZEBO=3
uint8 UNKNOWN=0
uint8 VALID=1
uint8 STALE=2
uint8 INVALID=3
uint8 UNAVAILABLE=4
builtin_interfaces/Time stamp
uint8 source
uint8 quality
uint32 age_ms
