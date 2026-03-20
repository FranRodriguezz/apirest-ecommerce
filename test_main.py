from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import pytest

from main import app, get_db
from database import Base

# Se configura una base de datos exclusiva para testing (para no borrar tus datos reales)
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_ecommerce.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# FastAPI usa esta DB falsa en vez de la original
def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

# Se crea el cliente que va a simular ser el Swagger/Navegador
client = TestClient(app)

# Esta "fixture" limpia y recrea las tablas vacías antes de CADA test
@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


# --- TESTS ---

def test_create_product():
    # Se simula el JSON que enviaría el usuario
    payload = {
        "sellerId": 1,
        "title": "Zapatillas de Test",
        "description": "Prueba automatizada",
        "price": 15000.50
    }
    
    # Se llama al endpoint usando el cliente simulado
    response = client.post("/products", json=payload)
    
    # Se verifica que el código de estado sea el correcto
    assert response.status_code == 201
    
    # Se verifica que la respuesta tenga los datos que mandamos
    data = response.json()["data"]
    assert data["title"] == "Zapatillas de Test"
    assert data["price"] == 15000.50
    assert "id" in data  # Se verifica que la base de datos le asignó un ID

def test_get_products():
    # Se crea un producto inicial
    client.post("/products", json={
        "sellerId": 1, "title": "A", "description": "B", "price": 10.0
    })
    
    # Se consulta el listado
    response = client.get("/products")
    
    # Se valida el estado y el contenido
    assert response.status_code == 200
    assert len(response.json()["data"]) >= 1

def test_delete_product_and_cascade():
    # Se crea un producto
    prod_res = client.post("/products", json={
        "sellerId": 1, "title": "Borrable", "description": "X", "price": 50.0
    })
    product_id = prod_res.json()["data"]["id"]
    
    # Se agrega al carrito del usuario 5
    client.post("/cart/5/items", json={"productId": product_id})
    
    # Se elimina el producto del catálogo
    del_res = client.delete(f"/products/{product_id}")
    assert del_res.status_code == 204
    
    # Se verifica la eliminación en cascada en el carrito
    cart_res = client.get("/cart/5")
    assert len(cart_res.json()["data"]["items"]) == 0
    assert cart_res.json()["data"]["totalPrice"] == 0.0

def test_cart_flow():
    # Se crea un producto para la prueba
    prod_res = client.post("/products", json={
        "sellerId": 2, "title": "Item Carrito", "description": "Y", "price": 100.0
    })
    product_id = prod_res.json()["data"]["id"]
    
    # Se agrega el ítem al carrito del usuario 10
    add_res = client.post("/cart/10/items", json={"productId": product_id})
    assert add_res.status_code == 201
    item_id = add_res.json()["data"]["id"]
    
    # Se limpia el carrito completamente
    wipe_res = client.delete("/cart/10")
    assert wipe_res.status_code == 204
    
    # Se verifica que el carrito quedó vacío
    check_res = client.get("/cart/10")
    assert check_res.status_code == 200
    assert len(check_res.json()["data"]["items"]) == 0

def test_get_and_update_product():
    # Se crea un producto base
    create_res = client.post("/products", json={
        "sellerId": 3, "title": "Original", "description": "Desc", "price": 100.0
    })
    product_id = create_res.json()["data"]["id"]
    
    # Se prueba obtener el producto específico (GET /products/{id})
    get_res = client.get(f"/products/{product_id}")
    assert get_res.status_code == 200
    assert get_res.json()["data"]["title"] == "Original"
    
    # Se prueba actualizar el producto (PUT /products/{id})
    update_res = client.put(f"/products/{product_id}", json={
        "title": "Modificado", "description": "Nueva desc", "price": 150.0
    })
    assert update_res.status_code == 200
    assert update_res.json()["data"]["title"] == "Modificado"
    assert update_res.json()["data"]["price"] == 150.0

def test_remove_specific_cart_item():
    # Se crea un producto
    prod_res = client.post("/products", json={
        "sellerId": 4, "title": "Item a borrar", "description": "Z", "price": 200.0
    })
    product_id = prod_res.json()["data"]["id"]
    
    # Se agrega al carrito del usuario 20
    add_res = client.post("/cart/20/items", json={"productId": product_id})
    item_id = add_res.json()["data"]["id"]
    
    # Se elimina específicamente ese ítem (DELETE /cart/{userId}/items/{cartItemId})
    delete_res = client.delete(f"/cart/20/items/{item_id}")
    assert delete_res.status_code == 204
    
    # Se verifica que el carrito quedó vacío y el total es 0
    check_res = client.get("/cart/20")
    assert len(check_res.json()["data"]["items"]) == 0
    assert check_res.json()["data"]["totalPrice"] == 0.0