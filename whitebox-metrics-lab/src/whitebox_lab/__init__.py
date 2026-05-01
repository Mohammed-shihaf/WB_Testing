"""White-box laboratory package: synthetic domains for coverage metrics drills."""

from importlib.metadata import PackageNotFoundError, version


def package_version() -> str:
    try:
        return version("whitebox-lab")
    except PackageNotFoundError:
        return "0.0.0-dev"


__version__ = package_version()

__all__ = ["__version__"]
