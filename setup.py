from setuptools import find_packages, setup

setup(
    name="atorch-cl24",
    version="0.1.0",
    description="Atorch CL24 measurement and control module via python-hid.",
    author="Evgeny Boger",
    author_email="boger@wirenboard.com",
    packages=find_packages(),
    install_requires=[
        "hidapi",  # Ensure the hid package is available via pip
    ],
    entry_points={
        "console_scripts": [
            "atorch-cli=atorch_cl24.cli:main",
        ],
    },
)
