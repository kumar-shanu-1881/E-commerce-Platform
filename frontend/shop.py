import json
import streamlit as st
import streamlit.components.v1 as components
from api import delete_api, get_api, get_backend_url, post_api, put_api


def show_products():
    st.header("Browse Products")

    ok_cat, cat_data = get_api("/api/products/categories")
    categories = ["All"] + (cat_data.get("categories", []) if ok_cat else [])

    col1, col2, col3, col4 = st.columns([3, 2, 1.5, 1.5])
    with col1:
        search_text = st.text_input("Search", placeholder="Search by name or description...")
    with col2:
        category = st.selectbox("Category", categories)
    with col3:
        min_price = st.number_input("Min Price", min_value=0.0, value=0.0, step=100.0)
    with col4:
        max_price = st.number_input("Max Price (0 = Any)", min_value=0.0, value=0.0, step=100.0)

    params = {}
    if search_text.strip():
        params["search"] = search_text.strip()
    if category != "All":
        params["category"] = category
    if min_price > 0:
        params["min_price"] = min_price
    if max_price > 0:
        params["max_price"] = max_price

    ok, res = get_api("/api/products", params=params)
    if not ok:
        st.error(res)
        return

    products = res.get("products", [])
    if not products:
        st.info("No products found.")
        return

    # Check which products are already in the user's wishlist
    wishlist_ids = set()
    if st.session_state.get("token"):
        ok_w, w_res = get_api("/api/wishlist")
        if ok_w:
            for item in w_res.get("wishlist", []):
                wishlist_ids.add(item["product_id"])

    st.caption(f"Showing {len(products)} products")

    # Display 3 products per row
    for i in range(0, len(products), 3):
        row = products[i : i + 3]
        cols = st.columns(3)

        for col, prod in zip(cols, row):
            with col:
                with st.container(border=True):
                    st.image(prod["image_url"], use_container_width=True)
                    st.subheader(prod["name"])
                    st.caption(f"{prod['category']} | Seller: {prod.get('seller_name', 'Store')}")
                    st.markdown(f"**Rs. {prod['price']:,.2f}**")

                    if prod["stock"] > 0:
                        st.caption(f"In stock: {prod['stock']}")
                    else:
                        st.error("Out of stock")

                    desc = prod.get("description", "")
                    if desc:
                        st.write(desc[:90] + ("..." if len(desc) > 90 else ""))

                    if st.session_state.get("token"):
                        b1, b2 = st.columns(2)
                        with b1:
                            if st.button(
                                "Add to Cart",
                                key=f"add_cart_{prod['id']}",
                                disabled=prod["stock"] <= 0,
                                use_container_width=True,
                            ):
                                ok_c, err_c = post_api("/api/cart", json_data={"product_id": prod["id"], "quantity": 1})
                                if ok_c:
                                    st.toast("Added to cart!")
                                    st.rerun()
                                else:
                                    st.error(err_c)

                        with b2:
                            in_wish = prod["id"] in wishlist_ids
                            label = "Remove ♥" if in_wish else "Wishlist ♡"
                            if st.button(label, key=f"wish_btn_{prod['id']}", use_container_width=True):
                                if in_wish:
                                    ok_d, err_d = delete_api(f"/api/wishlist/{prod['id']}")
                                    if ok_d:
                                        st.rerun()
                                    else:
                                        st.error(err_d)
                                else:
                                    ok_a, err_a = post_api("/api/wishlist", json_data={"product_id": prod["id"]})
                                    if ok_a:
                                        st.rerun()
                                    else:
                                        st.error(err_a)
                    else:
                        st.caption("Login to add items to cart or wishlist.")


def show_wishlist():
    st.header("My Wishlist")
    ok, res = get_api("/api/wishlist")
    if not ok:
        st.error(res)
        return

    items = res.get("wishlist", [])
    if not items:
        st.info("Your wishlist is empty.")
        return

    for entry in items:
        prod = entry.get("product")
        if not prod:
            continue
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([1.2, 3, 1.5, 1.5])
            with c1:
                st.image(prod["image_url"], use_container_width=True)
            with c2:
                st.subheader(prod["name"])
                st.caption(prod["category"])
                st.markdown(f"**Rs. {prod['price']:,.2f}**")
            with c3:
                if st.button("Move to Cart", key=f"move_{prod['id']}", disabled=prod["stock"] <= 0, use_container_width=True):
                    ok_c, err_c = post_api("/api/cart", json_data={"product_id": prod["id"], "quantity": 1})
                    if ok_c:
                        delete_api(f"/api/wishlist/{prod['id']}")
                        st.rerun()
                    else:
                        st.error(err_c)
            with c4:
                if st.button("Remove", key=f"rm_w_{prod['id']}", use_container_width=True):
                    ok_d, err_d = delete_api(f"/api/wishlist/{prod['id']}")
                    if ok_d:
                        st.rerun()
                    else:
                        st.error(err_d)


def razorpay_popup(rzp_data, user, address):
    backend_url = get_backend_url()
    token = st.session_state.get("token", "")

    html = f"""
    <div style="font-family: Arial, sans-serif; padding: 14px; border: 1px solid #d1d5db; border-radius: 8px; background: #ffffff; color: #111827;">
        <h4 style="margin-top:0; color:#111827;">Razorpay Test Checkout</h4>
        <p style="margin: 6px 0;">Order ID: <code>{rzp_data['razorpay_order_id']}</code></p>
        <p style="margin: 6px 0;">Total: <b>Rs. {rzp_data['amount']:,.2f}</b></p>
        <p style="margin: 6px 0; font-size: 12px; color: #4b5563;">
            Test Mode: use Razorpay test UPI (<code>success@razorpay</code>) or test card details.
        </p>
        <button id="pay-btn" style="background:#2563EB; color:white; border:none; padding:10px 18px; border-radius:6px; cursor:pointer; font-weight:600;">
            Pay Now (Test Mode)
        </button>
        <div id="msg" style="margin-top:10px; font-size:14px;"></div>
    </div>

    <script src="https://checkout.razorpay.com/v1/checkout.js"></script>
    <script>
        document.getElementById("pay-btn").onclick = function() {{
            var options = {{
                "key": {json.dumps(rzp_data['key_id'])},
                "amount": {int(rzp_data['amount_paise'])},
                "currency": {json.dumps(rzp_data['currency'])},
                "name": "ShopSphere",
                "description": "Test Mode Order Payment",
                "order_id": {json.dumps(rzp_data['razorpay_order_id'])},
                "prefill": {{
                    "name": {json.dumps(user.get('name', ''))},
                    "email": {json.dumps(user.get('email', ''))}
                }},
                "handler": async function(response) {{
                    var msg = document.getElementById("msg");
                    msg.innerHTML = "Verifying payment signature with backend...";
                    try {{
                        var r = await fetch({json.dumps(backend_url + '/api/orders/verify-payment')}, {{
                            method: "POST",
                            headers: {{
                                "Content-Type": "application/json",
                                "Authorization": "Bearer " + {json.dumps(token)}
                            }},
                            body: JSON.stringify({{
                                razorpay_order_id: response.razorpay_order_id,
                                razorpay_payment_id: response.razorpay_payment_id,
                                razorpay_signature: response.razorpay_signature,
                                shipping_address: {json.dumps(address)}
                            }})
                        }});
                        var data = await r.json();
                        if (r.ok) {{
                            msg.innerHTML = "<b style='color:green;'>Payment verified! Order #" + data.order.id + " placed and cart cleared. Click 'Refresh Cart & Orders' below.</b>";
                        }} else {{
                            msg.innerHTML = "<span style='color:red;'>Error: " + (data.error || "Verification failed") + "</span>";
                        }}
                    }} catch (err) {{
                        msg.innerHTML = "Could not verify automatically. Copy these into Manual Verification below:<br>" +
                            "Order ID: <code>" + response.razorpay_order_id + "</code><br>" +
                            "Payment ID: <code>" + response.razorpay_payment_id + "</code><br>" +
                            "Signature: <code>" + response.razorpay_signature + "</code>";
                    }}
                }}
            }};
            var rzp = new Razorpay(options);
            rzp.on("payment.failed", function(resp) {{
                document.getElementById("msg").innerHTML = "<span style='color:red;'>Payment failed: " + resp.error.description + "</span>";
            }});
            rzp.open();
        }};
    </script>
    """
    components.html(html, height=640, scrolling=True)


def show_cart():
    st.header("Cart & Checkout")
    ok, res = get_api("/api/cart")
    if not ok:
        st.error(res)
        return

    items = res.get("cart", [])
    total_amount = res.get("total_amount", 0.0)
    total_items = res.get("total_items", 0)

    if not items:
        st.info("Your cart is empty.")
        st.session_state.pop("pending_rzp_order", None)
        return

    for item in items:
        prod = item.get("product")
        if not prod:
            continue
        with st.container(border=True):
            c1, c2, c3, c4, c5 = st.columns([1, 2.2, 1.4, 1.2, 1.3])
            with c1:
                st.image(prod["image_url"], use_container_width=True)
            with c2:
                st.subheader(prod["name"])
                st.caption(f"Rs. {prod['price']:,.2f} each | Stock: {prod['stock']}")
            with c3:
                qty = st.number_input(
                    "Qty",
                    min_value=1,
                    max_value=max(1, prod["stock"]),
                    value=item["quantity"],
                    key=f"qty_{item['id']}",
                )
                if qty != item["quantity"]:
                    if st.button("Update", key=f"upd_{item['id']}"):
                        ok_u, err_u = put_api(f"/api/cart/{item['id']}", json_data={"quantity": int(qty)})
                        if ok_u:
                            st.rerun()
                        else:
                            st.error(err_u)
            with c4:
                st.markdown(f"**Subtotal**\n\nRs. {item['subtotal']:,.2f}")
            with c5:
                if st.button("Remove", key=f"del_{item['id']}"):
                    ok_d, err_d = delete_api(f"/api/cart/{item['id']}")
                    if ok_d:
                        st.rerun()
                    else:
                        st.error(err_d)

    st.divider()
    st.subheader(f"Total ({total_items} items): Rs. {total_amount:,.2f}")

    address = st.text_input(
        "Delivery Address",
        value=st.session_state.get("address", "MG Road, Bengaluru, Karnataka 560001"),
    )
    st.session_state["address"] = address

    if st.button("Checkout with Razorpay", type="primary"):
        ok_rzp, rzp_res = post_api("/api/orders/create-razorpay-order")
        if ok_rzp:
            st.session_state["pending_rzp_order"] = rzp_res
        else:
            st.error(rzp_res)

    pending = st.session_state.get("pending_rzp_order")
    if pending:
        razorpay_popup(pending, st.session_state.get("user", {}), address)

        if st.button("Refresh Cart & Orders"):
            st.session_state.pop("pending_rzp_order", None)
            st.rerun()

        with st.expander("Manual Payment Verification (Fallback)"):
            with st.form("manual_verify"):
                oid = st.text_input("Razorpay Order ID", value=pending.get("razorpay_order_id", ""))
                pid = st.text_input("Razorpay Payment ID")
                sig = st.text_input("Razorpay Signature")
                if st.form_submit_button("Verify & Save Order"):
                    ok_v, v_res = post_api(
                        "/api/orders/verify-payment",
                        json_data={
                            "razorpay_order_id": oid.strip(),
                            "razorpay_payment_id": pid.strip(),
                            "razorpay_signature": sig.strip(),
                            "shipping_address": address,
                        },
                    )
                    if ok_v:
                        st.success("Order placed!")
                        st.session_state.pop("pending_rzp_order", None)
                        st.rerun()
                    else:
                        st.error(v_res)


def show_my_orders():
    st.header("My Orders")
    ok, res = get_api("/api/orders/my")
    if not ok:
        st.error(res)
        return

    orders = res.get("orders", [])
    if not orders:
        st.info("No orders yet.")
        return

    for order in orders:
        with st.container(border=True):
            c1, c2, c3 = st.columns([2, 2, 1])
            c1.markdown(f"**Order #{order['id']}**")
            c2.caption(f"Date: {order['created_at'][:19].replace('T', ' ')}")
            c3.markdown(f"**Status:** `{order['status'].upper()}`")
            st.caption(f"Payment ID: {order['razorpay_payment_id']} | Address: {order['shipping_address']}")

            for item in order.get("items", []):
                st.write(f"- {item['product_name']} x {item['quantity']} (Rs. {item['subtotal']:,.2f})")
            st.markdown(f"**Total Paid: Rs. {order['total_amount']:,.2f}**")
