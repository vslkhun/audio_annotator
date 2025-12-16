"""Asset paths and resource management."""

#----------------------- Asset path utilities -----------------------#
#                                                                    #
#   get_resource_path(relative_path: str) -> Path                    #
#   get_icon_path(icon_name: str) -> Path                            #
#   get_font_path(font_name: str) -> Path                            #
#--------------------------------------------------------------------#

from pathlib import Path

# Get base path
BASE_PATH = Path(__file__).parent.parent.parent
RESOURCES_PATH = BASE_PATH / "resources"
ICONS_PATH = RESOURCES_PATH / "icons"
FONTS_PATH = RESOURCES_PATH / "fonts"


def get_resource_path(relative_path: str) -> Path:
    """Get absolute path to a resource file."""
    return BASE_PATH / relative_path


def get_icon_path(icon_name: str) -> Path:
    """Get path to an icon file."""
    return ICONS_PATH / icon_name


def get_font_path(font_name: str) -> Path:
    """Get path to a font file."""
    return FONTS_PATH / font_name

