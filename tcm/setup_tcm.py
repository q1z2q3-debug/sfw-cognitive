# SFW-TCM setup.py
import setuptools

with open("README_TCM.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

setuptools.setup(
    name="sfw-tcm",
    version="1.0.0",
    author="SFW Lab",
    author_email="",
    description="SFW-TCM 中医认知引擎 — SFW-20 认知固件在中医辨证领域的落地",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="",
    packages=["sfw_tcm"],
    classifiers=[
        "License :: OSI Approved :: Apache Software License",
        "Programming Language :: Python :: 3",
        "Operating System :: OS Independent",
        "Topic :: Scientific/Engineering :: Medical Science",
        "Intended Audience :: Healthcare Industry",
    ],
    python_requires=">=3.8",
    install_requires=[],
    extras_require={
        "api": ["fastapi>=0.100.0", "uvicorn>=0.23.0", "pydantic>=2.0"],
        "llm": ["torch>=2.0.0", "transformers>=4.30.0", "sentence-transformers>=2.2.0"],
        "graph": ["networkx>=3.0", "torch-geometric>=2.4.0"],
    },
    entry_points={
        "console_scripts": [
            "sfw-tcm=sfw_tcm.__main__:main",
        ],
    },
)
