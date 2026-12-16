from django.http import HttpResponse


def index(request):
    return HttpResponse("<h1>Добро пожаловать в Менеджер задач!</h1>")
