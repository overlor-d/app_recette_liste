from app import create_app

app = create_app()

if __name__ == "__main__":
    # Pratique en local sans Docker (port 4001 pour coller à la consigne)
    app.run(host="0.0.0.0", port=4001, debug=True)
