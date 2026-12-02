import streamlit as st
from api import delete_api, get_api, post_api, put_api

CATEGORIES = ["Electronics", "Fashion", "Home & Kitchen", "Books", "Sports", "Other"]


def show_add_product():
    st.header("Add Product")
    st.caption("Uploaded images go straight to Cloudinary.")

    with st.form("add_product_form", clear_on_submit=True):
        name = st.text_input("Product Name *")
        c1, c2, c3 = st.columns(3)
        with c1:
            category = st.selectbox("Category *", CATEGORIES)
        with c2:
            price = st.number_input("Price (Rs.) *", min_value=1.0, value=499.0, step=50.0)
        with c3:
            stock = st.number_input("Stock *", min_value=0, value=10, step=1)

        description = st.text_area("Description")
        img = st.file_uploader("Upload Image *", type=["png", "jpg", "jpeg", "webp"])

        if st.form_submit_button("Add Product", type="primary"):
            if not name.strip() or not img:
                st.error("Please enter product name and upload an image.")
                return

            form_data = {
                "name": name.strip(),
                "category": category,
                "price": str(price),
                "stock": str(int(stock)),
                "description": description.strip(),
            }
            files = {"image": (img.name, img.getvalue(), img.type)}

            with st.spinner("Uploading to Cloudinary..."):
                ok, res = post_api("/api/products", data=form_data, files=files)

            if ok:
                st.success(f"Added '{res['product']['name']}'!")
            else:
                st.error(res)


def show_manage_products():
    st.header("Manage Products")
    user = st.session_state.get("user", {})
    is_admin = user.get("role") == "admin"

    show_all = False
    if is_admin:
        show_all = st.checkbox("Show all store products", value=True)

    params = {"all": "true"} if (is_admin and show_all) else {}
    ok, res = get_api("/api/products/my", params=params)
    if not ok:
        st.error(res)
        return

    products = res.get("products", [])
    if not products:
        st.info("No products added yet.")
        return

    for prod in products:
        with st.container(border=True):
            c1, c2, c3 = st.columns([1.2, 3, 1.5])
            with c1:
                st.image(prod["image_url"], use_container_width=True)
            with c2:
                st.subheader(prod["name"])
                st.caption(f"{prod['category']} | Seller: {prod.get('seller_name', 'Store')}")
                st.write(f"Price: **Rs. {prod['price']:,.2f}** | Stock: **{prod['stock']}**")
                if prod.get("description"):
                    st.caption(prod["description"])
            with c3:
                if st.button("Delete", key=f"del_p_{prod['id']}", use_container_width=True):
                    ok_d, err_d = delete_api(f"/api/products/{prod['id']}")
                    if ok_d:
                        st.success("Deleted!")
                        st.rerun()
                    else:
                        st.error(err_d)

            with st.expander(f"Edit {prod['name']}"):
                with st.form(f"edit_p_{prod['id']}"):
                    e_name = st.text_input("Name", value=prod["name"])
                    ec1, ec2, ec3 = st.columns(3)
                    with ec1:
                        idx = CATEGORIES.index(prod["category"]) if prod["category"] in CATEGORIES else 0
                        e_cat = st.selectbox("Category", CATEGORIES, index=idx)
                    with ec2:
                        e_price = st.number_input("Price", min_value=1.0, value=float(prod["price"]), step=50.0)
                    with ec3:
                        e_stock = st.number_input("Stock", min_value=0, value=int(prod["stock"]), step=1)
                    e_desc = st.text_area("Description", value=prod.get("description", ""))
                    e_img = st.file_uploader("New Image (optional)", type=["png", "jpg", "jpeg", "webp"], key=f"eimg_{prod['id']}")

                    if st.form_submit_button("Save"):
                        payload = {
                            "name": e_name.strip(),
                            "category": e_cat,
                            "price": str(e_price),
                            "stock": str(int(e_stock)),
                            "description": e_desc.strip(),
                        }
                        files = {"image": (e_img.name, e_img.getvalue(), e_img.type)} if e_img else None
                        ok_u, err_u = put_api(f"/api/products/{prod['id']}", data=payload, files=files)
                        if ok_u:
                            st.success("Updated!")
                            st.rerun()
                        else:
                            st.error(err_u)


def show_sales_orders():
    st.header("Orders for My Products")
    ok, res = get_api("/api/orders/sales")
    if not ok:
        st.error(res)
        return

    orders = res.get("orders", [])
    if not orders:
        st.info("No one has ordered your products yet.")
        return

    for order in orders:
        with st.container(border=True):
            c1, c2, c3 = st.columns([2, 2, 1])
            c1.markdown(f"**Order #{order['id']}** | Buyer: {order['buyer_name']} ({order['buyer_email']})")
            c2.caption(f"Date: {order['created_at'][:19].replace('T', ' ')}")
            c3.markdown(f"**Status:** `{order['status'].upper()}`")
            st.caption(f"Address: {order['shipping_address']}")

            for item in order.get("items", []):
                st.write(f"- {item['product_name']} x {item['quantity']} (Rs. {item['subtotal']:,.2f})")
            st.markdown(f"**Your Share: Rs. {order['seller_total']:,.2f}**")
