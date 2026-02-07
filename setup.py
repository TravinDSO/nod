from setuptools import setup, find_packages

setup(
    name="nod",
    version="0.1.0",
    description="Portable voice-powered RAG assistant",
    packages=find_packages(),
    python_requires=">=3.11",
    entry_points={
        "console_scripts": [
            "nod=nod.main:main",
        ],
    },
)
