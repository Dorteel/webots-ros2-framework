from glob import glob
import os

from setuptools import find_packages, setup

package_name = 'webots_ros2_framework'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
        (os.path.join('share', package_name, 'resource'),
            glob('resource/*.urdf')),
        (os.path.join('share', package_name, 'worlds'),
            glob('../webots_project/worlds/*.wbt')),
        (os.path.join('share', package_name, 'worlds', 'textures'),
            glob('../webots_project/worlds/textures/*')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='kai',
    maintainer_email='dorteel@gmail.com',
    description='Generate scene and observation graphs from Webots robots.',
    license='Apache-2.0',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
        ],
    },
)
