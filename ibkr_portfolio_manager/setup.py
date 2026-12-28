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

# Read requirements (exclude dev-only tools)
_DEV_PACKAGES = ("pytest", "black", "flake8", "mypy")
try:
    with open("requirements.txt", "r", encoding="utf-8") as fh:
        requirements = [
            line.strip()
            for line in fh
            if line.strip()
            and not line.startswith("#")
            and not line.strip().lower().startswith(_DEV_PACKAGES)
        ]
except OSError:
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
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "Topic :: Office/Business :: Financial :: Investment",
    ],
    python_requires=">=3.10",
    install_requires=requirements,
    extras_require={
        "dev": ["pytest>=7.4.0", "pytest-asyncio>=0.21.0", "pytest-cov>=4.1.0", "black>=23.7.0", "flake8>=6.0.0", "mypy>=1.5.0"],
    },
    entry_points={
        "console_scripts": [
            "ibkr-dashboard=production_dashboard:app",
        ],
    },
    include_package_data=True,
)
