"""ComfyUI Character Consistency — trait-locked prompt nodes.

Define a character once (hair, eyes, outfit, accessories, features), then
compose prompts that keep those traits stable across generations.
"""

try:
    from .nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS
except ImportError:  # imported outside a package context (e.g. tests)
    from nodes import NODE_CLASS_MAPPINGS, NODE_DISPLAY_NAME_MAPPINGS

__all__ = ["NODE_CLASS_MAPPINGS", "NODE_DISPLAY_NAME_MAPPINGS"]
