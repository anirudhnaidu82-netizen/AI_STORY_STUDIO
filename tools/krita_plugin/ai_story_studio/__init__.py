"""Krita's plugin loader imports this module to register the dock widget."""

try:
    import krita
except ModuleNotFoundError as error:
    if error.name != "krita":
        raise
else:
    from .ai_story_studio import register_plugin

    register_plugin()
