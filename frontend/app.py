import streamlit as st
from admin import show_admin_dashboard
from api import get_api, post_api
from seller import show_add_product, show_manage_products, show_sales_orders
from shop import show_cart, show_my_orders, show_products, show_wishlist

st.set_page_config(page_title="ShopSphere", page_icon="🛒", layout="wide")


def get_cart_count():
    if not st.session_state.get("token"):
        return 0
    ok, res = get_api("/api/cart")
    if ok:
        return int(res.get("total_items", 0))
    return 0


def show_auth():
    st.header("Login or Create Account")
    tab_login, tab_reg = st.tabs(["Login", "Register"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Login", type="primary"):
                ok, res = post_api("/api/auth/login", json_data={"email": email.strip(), "password": password})
                if ok:
                    st.session_state["token"] = res["token"]
                    st.session_state["user"] = res["user"]
                    st.success("Logged in!")
                    st.rerun()
                else:
                    st.error(res)

        with st.expander("Test Accounts"):
            st.markdown(
                """
                | Role | Email | Password |
                |---|---|---|
                | Admin | `admin@example.com` | `admin123` |
                | Sales Person | `sales@example.com` | `sales123` |
                | User | `user@example.com` | `user123` |
                """
            )

    with tab_reg:
        with st.form("register_form"):
            name = st.text_input("Full Name")
            email = st.text_input("Email")
            password = st.text_input("Password (min 6 chars)", type="password")
            role = st.selectbox("Register As", ["user", "sales_person"])
            if st.form_submit_button("Register", type="primary"):
                ok, res = post_api(
                    "/api/auth/register",
                    json_data={"name": name.strip(), "email": email.strip(), "password": password, "role": role},
                )
                if ok:
                    st.session_state["token"] = res["token"]
                    st.session_state["user"] = res["user"]
                    st.success("Account created!")
                    st.rerun()
                else:
                    st.error(res)


def main():
    st.sidebar.title("ShopSphere")

    user = st.session_state.get("user")
    token = st.session_state.get("token")

    if user and token:
        role = user.get("role", "user")
        st.sidebar.success(f"Hi, **{user['name']}**\n\nRole: `{role}`")

        cart_count = get_cart_count()
        cart_label = f"Cart ({cart_count})"

        menu = ["Browse Products", "Wishlist", cart_label, "My Orders"]
        if role in ["admin", "sales_person"]:
            menu.extend(["Add Product", "Manage Products", "Sales Orders"])
        if role == "admin":
            menu.append("Admin Dashboard")

        page = st.sidebar.radio("Menu", menu)

        if st.sidebar.button("Logout", use_container_width=True):
            st.session_state.clear()
            st.rerun()

        if page == "Browse Products":
            show_products()
        elif page == "Wishlist":
            show_wishlist()
        elif page == cart_label:
            show_cart()
        elif page == "My Orders":
            show_my_orders()
        elif page == "Add Product":
            show_add_product()
        elif page == "Manage Products":
            show_manage_products()
        elif page == "Sales Orders":
            show_sales_orders()
        elif page == "Admin Dashboard":
            show_admin_dashboard()
    else:
        st.sidebar.info("Not logged in")
        page = st.sidebar.radio("Menu", ["Browse Products", "Login / Register"])
        if page == "Browse Products":
            show_products()
        else:
            show_auth()


if __name__ == "__main__":
    main()
