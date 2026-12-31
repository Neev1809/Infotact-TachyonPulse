"""Include the current Vite output in wheels without requiring Node at runtime."""
from pathlib import Path
from shutil import copytree

from setuptools import setup
from setuptools.command.build_py import build_py


class BuildDashboard(build_py):
    def run(self):
        super().run()
        source = Path("dashboard/dist")
        if (source / "index.html").is_file():
            copytree(source, Path(self.build_lib) / "tachyonpulse" / "static", dirs_exist_ok=True)


setup(cmdclass={"build_py": BuildDashboard})
