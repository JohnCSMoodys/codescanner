from setuptools import setup, find_packages

setup(
    name="codescanner",
    version="0.1.0",
    description="Static analysis CLI — metrics, smells, security, quality score",
    python_requires=">=3.9",
    packages=find_packages(exclude=["tests*"]),
    entry_points={
        "console_scripts": [
            "codescanner=codescanner.cli:main",
        ]
    },
)
