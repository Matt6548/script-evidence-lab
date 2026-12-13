from django import template

register = template.Library()


@register.filter
def label(t, key):
    return t.get(key, key)
