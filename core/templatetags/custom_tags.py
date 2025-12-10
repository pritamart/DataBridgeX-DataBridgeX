# core/templatetags/custom_tags.py
from django import template

register = template.Library()

@register.filter
def get_item(dictionary, key):
    """Allow dict lookup in template: {{ dict|get_item:key }}"""
    return dictionary.get(key, 0)
