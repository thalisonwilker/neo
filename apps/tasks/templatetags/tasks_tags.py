from django import template

from apps.tasks.models import Task
from apps.tasks.services import open_subtasks
from apps.tasks.views import ASK_SUBTASKS

register = template.Library()


@register.inclusion_tag("tasks/_subtasks_prompt.html", takes_context=True)
def subtasks_prompt(context):
    """Pergunta, uma única vez, se as subtarefas da tarefa recém-concluída também devem ser concluídas."""
    request = context.get("request")
    pk = request.session.pop(ASK_SUBTASKS, None) if request and hasattr(request, "session") else None
    task = Task.objects.filter(pk=pk, owner=request.user, status=Task.Status.DONE).first() if pk else None
    subtasks = open_subtasks(task) if task else []
    return {"task": task if subtasks else None, "subtasks": subtasks, "request": request,
            "csrf_token": context.get("csrf_token")}
