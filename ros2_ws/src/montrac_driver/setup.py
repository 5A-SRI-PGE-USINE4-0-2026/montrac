from glob import glob
from setuptools import setup

setup(
    name='montrac_driver', version='0.1.0', packages=['montrac_driver'],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/montrac_driver']),
        ('share/montrac_driver', ['package.xml']),
        ('share/montrac_driver/config', glob('config/*.yaml')),
        ('share/montrac_driver/launch', glob('launch/*.launch.py')),
    ],
    install_requires=['setuptools', 'montrac-modbus-core==0.1.0'],
    tests_require=['pytest'],
    zip_safe=False,
    description='Adaptation ROS 2 du démonstrateur Montrac A1 local',
    maintainer='Équipe Montrac UPSSITECH', maintainer_email='montrac@example.invalid',
    license='TODO: License declaration',
    entry_points={'console_scripts': [
        'direct_montrac_node = montrac_driver.direct_node:main',
        'direct_mock_server = montrac_driver.direct_server:main',
        'montrac_node = montrac_driver.montrac_node:main',
        'initialize_journal = montrac_driver.initialize_journal:main',
    ]},
)
