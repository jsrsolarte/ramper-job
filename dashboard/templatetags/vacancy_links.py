from django import template

from dashboard.links import vacancy_application_url


register = template.Library()


@register.filter
def application_url(vacancy):
    return vacancy_application_url(vacancy)
