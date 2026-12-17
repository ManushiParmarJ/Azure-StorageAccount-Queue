import os
import streamlit as st

from blob_service import upload_blob_from_stream, list_user_blobs
from queue_service import send_queue_message
from user_store import authenticate_user, create_user


def app():
    st.set_page_config(page_title="Blob Storage User Uploads", page_icon="📦")
    st.title("Azure Blob Storage Upload Portal")

    if "user" not in st.session_state:
        st.session_state.user = None

    with st.sidebar:
        st.header("User Account")
        if st.session_state.user is None:
            auth_tab = st.tabs(["Login", "Register"])

            with auth_tab[0]:
                username = st.text_input("Username", key="login_username")
                password = st.text_input("Password", type="password", key="login_password")
                if st.button("Login"):
                    user = authenticate_user(username, password)
                    if user:
                        st.session_state.user = user
                        st.success(f"Welcome back, {user['display_name']}!")
                    else:
                        st.error("Invalid username or password.")

            with auth_tab[1]:
                register_username = st.text_input("New username", key="register_username")
                register_display_name = st.text_input("Display name", key="register_display_name")
                register_password = st.text_input("New password", type="password", key="register_password")
                if st.button("Register"):
                    created = create_user(register_username, register_password, register_display_name)
                    if created:
                        st.success("User created. Please log in.")
                    else:
                        st.error("Could not create user. Username may already exist or fields are invalid.")
        else:
            st.markdown(f"**Signed in as:** {st.session_state.user['display_name']}  ")
            if st.button("Logout"):
                st.session_state.user = None
                st.experimental_rerun()

    if st.session_state.user is None:
        st.info("Please login or register to upload files.")
        return

    st.subheader("Upload a file")
    uploaded_file = st.file_uploader("Choose a file", type=None)
    if uploaded_file is not None:
        file_name = uploaded_file.name
        if st.button("Upload file"):
            try:
                blob_url = upload_blob_from_stream(f"{st.session_state.user['username']}/{file_name}", uploaded_file)
                st.success("Upload successful")
                st.write("Blob URL:", blob_url)
            except Exception as exc:
                st.error(f"Upload failed: {exc}")

    st.subheader("Send a message to Azure Queue")
    queue_message = st.text_area("Message to enqueue", key="queue_message")
    expiry_unit = st.selectbox(
        "Expiry interval unit",
        ["seconds", "minutes", "hours", "days"],
        index=1,
        key="expiry_unit",
    )
    expiry_amount = st.number_input(
        "Expiry amount (1-7)",
        min_value=1,
        max_value=7,
        value=1,
        step=1,
        key="expiry_amount",
    )
    base64_default = st.checkbox("Store message text as Base64 by default", value=True, key="queue_base64")
    if st.button("Send queue message"):
        try:
            result = send_queue_message(
                message=queue_message,
                expiry_amount=int(expiry_amount),
                expiry_unit=expiry_unit,
                keep_base64=base64_default,
            )
            st.success("Message added to Azure Queue successfully.")
            st.write("Queue name:", os.getenv("AZURE_QUEUE_NAME", "saturn"))
            st.write("Message ID:", result["message_id"])
            st.write("Expires in:", f"{expiry_amount} {expiry_unit}")
        except Exception as exc:
            st.error(f"Failed to send queue message: {exc}")

    st.subheader("Your uploaded files")
    try:
        blobs = list_user_blobs(st.session_state.user["username"])
        if not blobs:
            st.info("No files uploaded yet.")
        else:
            for blob in blobs:
                st.write(f"- {blob['name']} — [Open]({blob['url']})")
    except Exception as exc:
        st.error(f"Unable to list uploaded files: {exc}")


if __name__ == "__main__":
    app()
