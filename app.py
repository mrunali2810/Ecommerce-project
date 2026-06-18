from flask import Flask, render_template, request, jsonify
from database import get_supabase
from flasgger import Swagger
from functools import wraps
import jwt
import datetime

app = Flask(__name__)
Swagger(app)

SECRET_KEY = "your-secret-key"


# ── Generate Token ──────────────────────────────────────────────────────────
def generate_token(user_id, email):
    payload = {
        "user_id": user_id,
        "email": email,
        "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=24)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")


# ── Verify Token ────────────────────────────────────────────────────────────
def verify_token(token):
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


# ── Protect Route Decorator ─────────────────────────────────────────────────
def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return jsonify({"error": "Token missing"}), 401
        token = auth_header.split(" ")[1]
        payload = verify_token(token)
        if not payload:
            return jsonify({"error": "Invalid or expired token"}), 401
        request.user = payload
        return f(*args, **kwargs)
    return decorated


# ════════════════════════════════════════════════════════════════════════════
# PAGE ROUTES  (render HTML templates)
# ════════════════════════════════════════════════════════════════════════════

@app.route('/')
def login_page():
    return render_template("login.html")

@app.route('/register-page')
def register_page():
    return render_template("register.html")

@app.route('/products-page')
def products_page():
    return render_template("products.html")

@app.route('/cart-page')
def cart_page():
    return render_template("cart.html")

@app.route('/orders-page')
def orders_page():
    return render_template("orders.html")

@app.route('/profile-page')
def profile_page():
    return render_template("profile.html")


# ════════════════════════════════════════════════════════════════════════════
# AUTH ROUTES
# ════════════════════════════════════════════════════════════════════════════

@app.route('/register', methods=['POST'])
def register():
    """
    Register a new user
    ---
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        schema:
          required: [name, email, password]
          properties:
            name:
              type: string
              example: Mrunali
            email:
              type: string
              example: mrunali@example.com
            password:
              type: string
              example: pass123
    responses:
      201:
        description: Registered successfully
      400:
        description: Email already exists
    """
    data = request.get_json(force=True, silent=True)
    if not data:
        return jsonify({"error": "Invalid or missing JSON body"}), 400
    supabase = get_supabase()

    existing = supabase.table("user").select("*").eq("email", data["email"]).execute()
    if existing.data:
        return jsonify({"error": "Email already registered"}), 400

    result = supabase.table("user").insert({
        "name": data["name"],
        "email": data["email"],
        "password": data["password"]
    }).execute()

    user = result.data[0]
    token = generate_token(user["id"], user["email"])
    return jsonify({"message": "Registered successfully", "token": token}), 201


@app.route('/login', methods=['POST'])
def login():
    """
    Login and receive JWT token
    ---
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        schema:
          required: [email, password]
          properties:
            email:
              type: string
              example: mrunali@example.com
            password:
              type: string
              example: pass123
    responses:
      200:
        description: Login successful
      401:
        description: Invalid credentials
    """
    data = request.get_json(force=True, silent=True)
    if not data:
        return jsonify({"error": "Invalid or missing JSON body"}), 400
    supabase = get_supabase()

    result = supabase.table("user").select("*").eq("email", data["email"]).eq("password", data["password"]).execute()
    if not result.data:
        return jsonify({"error": "Invalid email or password"}), 401

    user = result.data[0]
    token = generate_token(user["id"], user["email"])
    return jsonify({"message": "Login successful", "token": token}), 200


# ════════════════════════════════════════════════════════════════════════════
# USER / PROFILE ROUTES
# ════════════════════════════════════════════════════════════════════════════

@app.route('/profile', methods=['GET'])
@token_required
def profile():
    """
    Get current user profile (JWT protected)
    ---
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
    responses:
      200:
        description: User profile data
      401:
        description: Unauthorized
    """
    supabase = get_supabase()
    user_id = request.user["user_id"]
    result = supabase.table("user").select("id, name, email").eq("id", user_id).execute()
    return jsonify(result.data[0]), 200


@app.route('/profile/update', methods=['PUT'])
@token_required
def update_profile():
    """
    Update user profile (JWT protected)
    ---
    consumes:
      - application/json
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
      - in: body
        name: body
        schema:
          properties:
            name:
              type: string
              example: Mrunali Updated
            password:
              type: string
              example: newpass123
    responses:
      200:
        description: Profile updated successfully
      401:
        description: Unauthorized
    """
    data = request.get_json()
    supabase = get_supabase()
    user_id = request.user["user_id"]

    update_data = {}
    if "name" in data:
        update_data["name"] = data["name"]
    if "password" in data:
        update_data["password"] = data["password"]

    result = supabase.table("user").update(update_data).eq("id", user_id).execute()
    return jsonify({"message": "Profile updated successfully", "user": result.data[0]}), 200


@app.route('/account/delete', methods=['DELETE'])
@token_required
def delete_account():
    """
    Delete user account (JWT protected)
    ---
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
    responses:
      200:
        description: Account deleted successfully
      401:
        description: Unauthorized
    """
    supabase = get_supabase()
    user_id = request.user["user_id"]

    supabase.table("user").delete().eq("id", user_id).execute()
    # Frontend should clear localStorage and redirect to /
    return jsonify({"message": "Account deleted successfully"}), 200


# ════════════════════════════════════════════════════════════════════════════
# PRODUCT ROUTES
# ════════════════════════════════════════════════════════════════════════════

@app.route('/products', methods=['GET'])
def get_products():
    """
    Get all products
    ---
    responses:
      200:
        description: List of all products
    """
    supabase = get_supabase()
    result = supabase.table("product").select("*").execute()
    return jsonify(result.data), 200


@app.route('/products/create', methods=['POST'])
@token_required
def create_product():
    """
    Create a new product (JWT protected)
    ---
    consumes:
      - application/json
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
      - in: body
        name: body
        schema:
          required: [name, price, description, stock]
          properties:
            name:
              type: string
              example: Wireless Headphones
            price:
              type: number
              example: 1999.99
            description:
              type: string
              example: High quality noise cancelling headphones
            stock:
              type: integer
              example: 50
    responses:
      201:
        description: Product created successfully
      401:
        description: Unauthorized
    """
    data = request.get_json()
    supabase = get_supabase()

    result = supabase.table("product").insert({
        "name": data["name"],
        "price": data["price"],
        "description": data["description"],
        "stock": data["stock"],
        "created_by": request.user["user_id"]
    }).execute()

    return jsonify({"message": "Product created successfully", "product": result.data[0]}), 201


@app.route('/products/<int:product_id>', methods=['PUT'])
@token_required
def update_product(product_id):
    """
    Update a product (JWT protected)
    ---
    consumes:
      - application/json
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
      - name: product_id
        in: path
        type: integer
        required: true
        example: 1
      - in: body
        name: body
        schema:
          properties:
            name:
              type: string
              example: Updated Headphones
            price:
              type: number
              example: 1799.99
            description:
              type: string
              example: Updated description
            stock:
              type: integer
              example: 30
    responses:
      200:
        description: Product updated successfully
      401:
        description: Unauthorized
    """
    data = request.get_json()
    supabase = get_supabase()

    result = supabase.table("product").update(data).eq("id", product_id).execute()
    return jsonify({"message": "Product updated successfully", "product": result.data[0]}), 200


@app.route('/products/<int:product_id>', methods=['DELETE'])
@token_required
def delete_product(product_id):
    """
    Delete a product (JWT protected)
    ---
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
      - name: product_id
        in: path
        type: integer
        required: true
        example: 1
    responses:
      200:
        description: Product deleted successfully
      401:
        description: Unauthorized
    """
    supabase = get_supabase()
    supabase.table("product").delete().eq("id", product_id).execute()
    return jsonify({"message": "Product deleted successfully"}), 200


# ════════════════════════════════════════════════════════════════════════════
# CART ROUTES
# ════════════════════════════════════════════════════════════════════════════

@app.route('/cart', methods=['GET'])
@token_required
def get_cart():
    """
    Get current user's cart items (JWT protected)
    ---
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
    responses:
      200:
        description: List of cart items
    """
    supabase = get_supabase()
    user_id = request.user["user_id"]
    result = supabase.table("cart").select("*, product(*)").eq("user_id", user_id).execute()
    return jsonify(result.data), 200


@app.route('/cart/add', methods=['POST'])
@token_required
def add_to_cart():
    """
    Add a product to cart (JWT protected)
    ---
    consumes:
      - application/json
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
      - in: body
        name: body
        schema:
          required: [product_id, quantity]
          properties:
            product_id:
              type: integer
              example: 1
            quantity:
              type: integer
              example: 2
    responses:
      201:
        description: Item added to cart
    """
    data = request.get_json()
    supabase = get_supabase()
    user_id = request.user["user_id"]

    # Check if item already in cart — update quantity if so
    existing = supabase.table("cart").select("*") \
        .eq("user_id", user_id).eq("product_id", data["product_id"]).execute()

    if existing.data:
        new_qty = existing.data[0]["quantity"] + data["quantity"]
        result = supabase.table("cart").update({"quantity": new_qty}) \
            .eq("id", existing.data[0]["id"]).execute()
        return jsonify({"message": "Cart updated", "cart": result.data[0]}), 200

    result = supabase.table("cart").insert({
        "user_id": user_id,
        "product_id": data["product_id"],
        "quantity": data["quantity"]
    }).execute()
    return jsonify({"message": "Added to cart", "cart": result.data[0]}), 201


@app.route('/cart/remove/<int:cart_item_id>', methods=['DELETE'])
@token_required
def remove_from_cart(cart_item_id):
    """
    Remove an item from cart (JWT protected)
    ---
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
      - name: cart_item_id
        in: path
        type: integer
        required: true
    responses:
      200:
        description: Item removed from cart
    """
    supabase = get_supabase()
    supabase.table("cart").delete().eq("id", cart_item_id).execute()
    return jsonify({"message": "Item removed from cart"}), 200


# ════════════════════════════════════════════════════════════════════════════
# ORDER ROUTES
# ════════════════════════════════════════════════════════════════════════════

@app.route('/orders', methods=['GET'])
@token_required
def get_orders():
    """
    Get current user's orders (JWT protected)
    ---
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
    responses:
      200:
        description: List of orders
    """
    supabase = get_supabase()
    user_id = request.user["user_id"]
    result = supabase.table("order").select("*, order_items(*, product(*))") \
        .eq("user_id", user_id).execute()
    return jsonify(result.data), 200


@app.route('/orders/place', methods=['POST'])
@token_required
def place_order():
    """
    Place an order from cart items (JWT protected)
    ---
    parameters:
      - name: Authorization
        in: header
        type: string
        required: true
        description: "Format: Bearer <token>"
    responses:
      201:
        description: Order placed successfully
      400:
        description: Cart is empty
    """
    supabase = get_supabase()
    user_id = request.user["user_id"]

    # Fetch cart items
    cart_items = supabase.table("cart").select("*, product(*)") \
        .eq("user_id", user_id).execute()

    if not cart_items.data:
        return jsonify({"error": "Cart is empty"}), 400

    # Calculate total
    total = sum(item["quantity"] * item["product"]["price"] for item in cart_items.data)

    # Create order
    order = supabase.table("order").insert({
        "user_id": user_id,
        "total": total,
        "status": "placed"
    }).execute()

    order_id = order.data[0]["id"]

    # Insert order items
    order_items = [{
        "order_id": order_id,
        "product_id": item["product_id"],
        "quantity": item["quantity"],
        "price": item["product"]["price"]
    } for item in cart_items.data]

    supabase.table("order_items").insert(order_items).execute()

    # Clear cart
    supabase.table("cart").delete().eq("user_id", user_id).execute()

    return jsonify({"message": "Order placed successfully", "order_id": order_id}), 201


if __name__ == "__main__":
    app.run(debug=True)