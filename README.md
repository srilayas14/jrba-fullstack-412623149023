## Live Website
https://aadukalam-sports-arena-yvz8.onrender.com/

## Live API Health
https://aadukalam-sports-arena-yvz8.onrender.com/api/health
# Aadukalam Sports Arena

## Project Summary
A web-based sports arena booking system that allows users to view courts, check availability, get booking quotes and manage reservations.

## Technologies Used
- Python
- Flask
- SQLite
- HTML
- CSS
- JavaScript
- Pytest
- Node.js

## How to Run the Project

1. Install Python.
2. Install the required packages:

```bash
python -m pip install -r requirements.txt
```

3. Start the application:

```bash
python app.py
```

4. Open the browser and visit:

http://127.0.0.1:5000

## API Endpoints

- GET `/api/health` – Check application status.
- GET `/api/courts` – View available courts.
- GET `/api/courts/1` – View court details.
- GET `/api/quote` – Calculate booking price.
- POST `/api/auth/login` – User login.
- GET `/api/bookings/mine` – View personal bookings.

## Testing

Run Python tests:

```bash
python -m pytest
```

Run JavaScript tests:

```bash
node --test tests/quote.test.js
```

## Security
The project uses login authentication, role-based access and input validation.

## Future Improvements
- Online payment integration.
- Improved mobile experience.
- Booking notifications.
- Live deployment.
