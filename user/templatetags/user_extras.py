from django import template

register = template.Library()


@register.filter
def get_item(mapping, key):
    """Get item from a dict-like object safely in templates."""
    if isinstance(mapping, dict):
        return mapping.get(key)
    return None
