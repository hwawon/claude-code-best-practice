from setuptools import setup, find_packages

setup(
    name="claude-automator",
    version="0.1.0",
    description="A Python daemon to automate Claude Code monitoring, healing, and auditing.",
    author="Your Name",
    packages=find_packages(),
    install_requires=[
        "fastapi",
        "uvicorn",
        "rich"
    ],
    entry_points={
        "console_scripts": [
            "claude-automator=claude_automator.cli:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
    ],
    python_requires=">=3.7",
)
