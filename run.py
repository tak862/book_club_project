from app import create_app

# აპლიკაციის შექმნა ქარხნული ფუნქციით
app = create_app()

if __name__ == '__main__':
    # სერვერის ჩართვა დეველოპმენტ (Debug) რეჟიმში
    app.run(debug=True)