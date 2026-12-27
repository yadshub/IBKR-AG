"""
Setup script for Enhanced IBKR Portfolio Manager
"""

from setuptools import setup, find_packages

# Read README file
try:
    with open("README.md", "r", encoding="utf-8") as fh:
        long_description = fh.read()
except:
    long_description = "Enhanced IBKR Portfolio Manager"

# Read requirements
try:
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]
except:
    requirements = ["flask>=2.3.0", "pandas>=1.5.0", "ib-insync>=0.9.86"]

setup(
    name="enhanced-ibkr-portfolio-manager",
    version="2.0.0",
    author="Enhanced IBKR Dashboard Team",
    description="Professional-grade AI-powered portfolio management dashboard for Interactive Brokers",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Financial and Insurance Industry",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.7",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Topic :: Office/Business :: Financial :: Investment",
    ],
    python_requires=">=3.7",
    install_requires=requirements,
    extras_require={
        "dev": ["pytest", "pytest-asyncio", "black", "flake8"],
    },
    entry_points={
        "console_scripts": [
            "ibkr-dashboard=dashboard.app:main",
        ],
    },
    include_package_data=True,
)
