from app.models.customer import CustomerRepository, Customer

def test_create_list_cycle(tmp_path, monkeypatch):
    # перенаправим БД во временную папку, если захотите доработать
    repo = CustomerRepository()  # в скелете использует стандартный путь
    cid = repo.create(Customer(id=None, full_name="Тест Тестович", phone="123", email="a@b.c"))
    items = repo.list()
    assert any(c.id == cid for c in items)
