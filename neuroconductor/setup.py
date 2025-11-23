"""
NeuroConductor - Brain-Computer Interface for Muse-2
"""

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="neuroconductor",
    version="0.1.0",
    author="NeuroConductor Team",
    author_email="neuroconductor@example.com",
    description="Brain-Computer Interface system for Muse-2 with AI orchestration",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/arsleo0/AI-Brainwaves-Automation-Collabration",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 3 - Alpha",
        "Intended Audience :: Developers",
        "Intended Audience :: Science/Research",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Scientific/Engineering :: Human Machine Interfaces",
        "Topic :: Scientific/Engineering :: Artificial Intelligence",
    ],
    python_requires=">=3.9",
    install_requires=requirements,
    extras_require={
        "dev": [
            "pytest>=7.4.0",
            "pytest-asyncio>=0.21.0",
            "pytest-cov>=4.1.0",
            "black>=23.0.0",
            "isort>=5.12.0",
            "mypy>=1.4.0",
        ],
    },
    entry_points={
        "console_scripts": [
            "neuroconductor=neuroconductor.cli:main",
            "nc-dashboard=neuroconductor.visualization.dashboard:main",
            "nc-calibrate=neuroconductor.training.calibration:main",
        ],
    },
    include_package_data=True,
    package_data={
        "neuroconductor": [
            "config/*.yaml",
            "config/user_profiles/*.yaml",
        ],
    },
)
