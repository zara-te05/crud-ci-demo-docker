import pytest

from crud_app.repository import TaskNotFoundError, TaskRepository


@pytest.fixture
def repo():
    r = TaskRepository(":memory:")
    yield r
    r.close()


def test_create_and_get(repo):
    task = repo.create("  Comprar pan  ")
    assert task.id == 1
    assert task.title == "Comprar pan"
    assert repo.get(task.id) == task


def test_create_empty_title_fails(repo):
    with pytest.raises(ValueError):
        repo.create("   ")


def test_list(repo):
    repo.create("A")
    repo.create("B")
    assert [t.title for t in repo.list()] == ["A", "B"]


def test_update(repo):
    task = repo.create("Viejo")
    updated = repo.update(task.id, title="Nuevo", done=True)
    assert updated.title == "Nuevo"
    assert updated.done is True
    assert repo.get(task.id).done is True


def test_update_missing(repo):
    with pytest.raises(TaskNotFoundError):
        repo.update(99, title="X")


def test_delete(repo):
    task = repo.create("Borrar")
    repo.delete(task.id)
    with pytest.raises(TaskNotFoundError):
        repo.get(task.id)


def test_delete_missing(repo):
    with pytest.raises(TaskNotFoundError):
        repo.delete(42)


def test_priority_default_and_update(repo):
    task = repo.create("Con prioridad")
    assert task.priority == "medium"
    assert repo.update(task.id, priority="low").priority == "low"
    with pytest.raises(ValueError):
        repo.create("Mala", priority="urgent")
