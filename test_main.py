"""
Suite de pruebas End-to-End (E2E) y de integración para la API REST.
Utiliza Pytest y TestClient de FastAPI sobre una base de datos SQLite en memoria
para validar la lógica de negocio sin afectar el entorno de producción.
"""

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
import pytest

from main import app, get_db
from database import Base

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_ecommerce.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    """
    Sobrescribe la dependencia de base de datos de FastAPI para inyectar 
    una sesión de prueba aislada durante la ejecución de los tests.
    """
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_database():
    """
    Fixture autoejecutable que recrea las tablas de la base de datos 
    antes de cada prueba individual, garantizando un entorno limpio.
    """
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

# --- TESTS ORIGINALES ---

def test_create_product():
    """Verifica la creación exitosa de un producto y la correcta asignación de su identificador."""
    payload = {
        "sellerId": 1,
        "title": "Zapatillas de Test",
        "description": "Prueba automatizada",
        "price": 15000.50
    }
    
    response = client.post("/products", json=payload)
    
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["title"] == "Zapatillas de Test"
    assert data["price"] == 15000.50
    assert "id" in data

def test_get_products():
    """Verifica la correcta obtención del catálogo completo de productos."""
    client.post("/products", json={
        "sellerId": 1, "title": "A", "description": "B", "price": 10.0
    })
    
    response = client.get("/products")
    
    assert response.status_code == 200
    assert len(response.json()["data"]) >= 1

def test_delete_product_and_cascade():
    """
    Verifica la eliminación de un producto del catálogo y valida la restricción
    de borrado en cascada sobre los ítems asociados en los carritos de los usuarios.
    """
    prod_res = client.post("/products", json={
        "sellerId": 1, "title": "Borrable", "description": "X", "price": 50.0
    })
    product_id = prod_res.json()["data"]["id"]
    
    client.post("/cart/5/items", json={"productId": product_id})
    
    del_res = client.delete(f"/products/{product_id}")
    assert del_res.status_code == 204
    
    cart_res = client.get("/cart/5")
    assert len(cart_res.json()["data"]["items"]) == 0
    assert cart_res.json()["data"]["totalPrice"] == 0.0

def test_cart_flow():
    """
    Verifica el flujo integral de gestión del carrito: agregado de ítems, 
    verificación del código de estado y limpieza total del contenido.
    """
    prod_res = client.post("/products", json={
        "sellerId": 2, "title": "Item Carrito", "description": "Y", "price": 100.0
    })
    product_id = prod_res.json()["data"]["id"]
    
    add_res = client.post("/cart/10/items", json={"productId": product_id})
    assert add_res.status_code == 201
    
    wipe_res = client.delete("/cart/10")
    assert wipe_res.status_code == 204
    
    check_res = client.get("/cart/10")
    assert check_res.status_code == 200
    assert len(check_res.json()["data"]["items"]) == 0

def test_get_and_update_product():
    """Verifica la obtención de un producto específico y su posterior actualización."""
    create_res = client.post("/products", json={
        "sellerId": 3, "title": "Original", "description": "Desc", "price": 100.0
    })
    product_id = create_res.json()["data"]["id"]
    
    get_res = client.get(f"/products/{product_id}")
    assert get_res.status_code == 200
    assert get_res.json()["data"]["title"] == "Original"
    
    update_res = client.put(f"/products/{product_id}", json={
        "title": "Modificado", "description": "Nueva desc", "price": 150.0
    })
    assert update_res.status_code == 200
    assert update_res.json()["data"]["title"] == "Modificado"
    assert update_res.json()["data"]["price"] == 150.0

def test_remove_specific_cart_item():
    """
    Verifica la eliminación individual de un ítem dentro de un carrito 
    y la correcta actualización del cálculo del precio total.
    """
    prod_res = client.post("/products", json={
        "sellerId": 4, "title": "Item a borrar", "description": "Z", "price": 200.0
    })
    product_id = prod_res.json()["data"]["id"]
    
    client.post("/cart/20/items", json={"productId": product_id})
    item_id = client.get("/cart/20").json()["data"]["items"][0]["id"]
    
    delete_res = client.delete(f"/cart/20/items/{item_id}")
    assert delete_res.status_code == 204
    
    check_res = client.get("/cart/20")
    assert len(check_res.json()["data"]["items"]) == 0
    assert check_res.json()["data"]["totalPrice"] == 0.0

# --- NUEVOS TESTS PARA LAS CORRECCIONES ---

def test_validation_error_returns_400():
    """FALLO 1: Verifica que falten campos devuelva 400 y no 422."""
    payload = {
        "sellerId": 1,
        "price": 100.0
    }
    response = client.post("/products", json=payload)
    assert response.status_code == 400
    assert response.headers.get("content-type") == "application/problem+json"

    data = response.json()
    assert isinstance(data["detail"], str)

def test_reject_boolean_values():
    """FALLO 2: Verifica que enviar booleanos en int o float devuelva 400."""
    payload = {
        "sellerId": True,
        "title": "Producto Booleano",
        "description": "Test",
        "price": False
    }
    response = client.post("/products", json=payload)
    assert response.status_code == 400

def test_reject_empty_strings():
    """FALLO 3: Verifica que enviar strings vacíos en title o desc devuelva 400."""
    payload = {
        "sellerId": 1,
        "title": "",
        "description": "   ",
        "price": 100.0
    }
    response = client.post("/products", json=payload)
    assert response.status_code == 400

def test_price_rounding():
    """FALLO 4: Verifica que el precio se redondee correctamente a 2 decimales."""
    
    res1 = client.post("/products", json={
        "sellerId": 1, "title": "Redondeo A", "description": "Test", "price": 10.999
    })
    assert res1.status_code == 201
    assert res1.json()["data"]["price"] == 11.00

    res2 = client.post("/products", json={
        "sellerId": 1, "title": "Redondeo B", "description": "Test", "price": 1.005
    })
    assert res2.status_code == 201
    assert res2.json()["data"]["price"] == 1.01

def test_reject_negative_product_id():
    """FALLO 5: Verifica que enviar un productId negativo al carrito devuelva 400 en vez de 404."""

    response = client.post("/cart/1/items", json={"productId": -1})
    assert response.status_code == 400