
const loginForm = document.getElementById("login-form");
const registerForm = document.getElementById("register-form");

const loginEmail = document.getElementById("login-email");
const loginPassword = document.getElementById("login-password");

const regName = document.getElementById("reg-name");
const regEmail = document.getElementById("reg-email");
const regPassword = document.getElementById("reg-password");

const userInfo = document.getElementById("user-info");
const logoutBtn = document.getElementById("logout-btn");
const message = document.getElementById("message");

const courtSelect = document.getElementById("court-select");
const dateInput = document.getElementById("date-input");
const hoursSelect = document.getElementById("hours-select");

const slotsContainer = document.getElementById("slots");
const quoteElement = document.getElementById("quote");
const bookingsList = document.getElementById("my-bookings");
const bookBtn = document.getElementById("book-btn");

let courts = [];
let selectedHour = null;
let currentUser = null;

function showMessage(text) {
    message.textContent = text;
}

function money(amount) {
    return typeof formatRupees === "function"
        ? formatRupees(amount)
        : "?" + Number(amount).toLocaleString("en-IN");
}

function getSlotLabel(hour) {
    return typeof slotLabel === "function"
        ? slotLabel(hour)
        : String(hour).padStart(2, "0") + ":00";
}

async function api(url, options = {}) {
    const settings = {
        credentials: "same-origin",
        ...options,
        headers: { ...(options.headers || {}) }
    };

    if (options.body) {
        settings.headers["Content-Type"] = "application/json";
    }

    const response = await fetch(url, settings);
    let data = {};

    try {
        data = await response.json();
    } catch (error) {
        data = {};
    }

    if (!response.ok) {
        throw new Error(data.error || data.message || "Something went wrong.");
    }

    return data;
}

async function loadCourts() {
    try {
        const data = await api("/api/courts");
        courts = data.courts || [];
        courtSelect.replaceChildren();

        courts.forEach(court => {
            const option = document.createElement("option");
            option.value = court.id;
            option.textContent =
                court.name + " - " + money(court.price_per_hour) + "/hour";
            courtSelect.appendChild(option);
        });

        if (courts.length > 0) {
            await loadSlots();
        }
    } catch (error) {
        showMessage(error.message);
    }
}

async function updateQuote() {
    const court = courts.find(
        item => String(item.id) === String(courtSelect.value)
    );

    if (!court || selectedHour === null) {
        quoteElement.textContent = "Select an available slot to see the price.";
        return;
    }

    try {
        const params = new URLSearchParams({
            court_id: court.id,
            date: dateInput.value,
            start_hour: selectedHour,
            hours: Number(hoursSelect.value)
        });

        const data = await api("/api/quote?" + params.toString());

        quoteElement.textContent =
            "Subtotal: " + money(data.subtotal) +
            " | GST: " + money(data.gst) +
            " | Total: " + money(data.total);
    } catch (error) {
        quoteElement.textContent = error.message;
    }
}

async function loadSlots() {
    selectedHour = null;
    slotsContainer.replaceChildren();
    updateQuote();

    if (!courtSelect.value || !dateInput.value) return;

    try {
        const url = "/api/courts/" + courtSelect.value +
            "/slots?date=" + encodeURIComponent(dateInput.value);

        const data = await api(url);
        const slots = data.slots || [];

        slots.forEach(slot => {
            const hour = slot.hour ?? slot.start_hour;
            const available = slot.available ?? slot.is_available ??
                (slot.status === "available");

            const button = document.createElement("button");
            button.type = "button";
            button.textContent = getSlotLabel(Number(hour));

            if (available) {
                button.className = "available";
                button.addEventListener("click", () => {
                    selectedHour = Number(hour);

                    document.querySelectorAll("#slots button").forEach(item => {
                        item.classList.remove("selected");
                    });

                    button.classList.add("selected");
                    updateQuote();
                });
            } else {
                button.className = "booked";
                button.disabled = true;
            }

            slotsContainer.appendChild(button);
        });

        if (slots.length === 0) {
            slotsContainer.textContent = "No slots available for this date.";
        }
    } catch (error) {
        slotsContainer.textContent = error.message;
    }
}

registerForm.addEventListener("submit", async event => {
    event.preventDefault();

    try {
        const data = await api("/api/auth/register", {
            method: "POST",
            body: JSON.stringify({
                name: regName.value.trim(),
                email: regEmail.value.trim(),
                password: regPassword.value
            })
        });

        showMessage(data.message || "Registration successful. Please login.");
        registerForm.reset();
    } catch (error) {
        showMessage(error.message);
    }
});

loginForm.addEventListener("submit", async event => {
    event.preventDefault();

    try {
        const data = await api("/api/auth/login", {
            method: "POST",
            body: JSON.stringify({
                email: loginEmail.value.trim(),
                password: loginPassword.value
            })
        });

        showMessage(data.message || "Login successful.");
        loginForm.reset();
        await checkLogin();
        await loadSlots();
    } catch (error) {
        showMessage(error.message);
    }
});

async function checkLogin() {
    try {
        const data = await api("/api/auth/me");
        currentUser = data.user;

        if (currentUser) {
            userInfo.textContent =
                "Logged in as " + (currentUser.name || currentUser.email);
            logoutBtn.hidden = false;
        }

        await loadBookings();
    } catch (error) {
        currentUser = null;
        userInfo.textContent = "Not logged in";
        logoutBtn.hidden = true;
        bookingsList.textContent = "Please login to view your bookings.";
    }
}

logoutBtn.addEventListener("click", async () => {
    try {
        const data = await api("/api/auth/logout", { method: "POST" });
        currentUser = null;
        userInfo.textContent = "Not logged in";
        logoutBtn.hidden = true;
        bookingsList.textContent = "Please login to view your bookings.";
        showMessage(data.message || "Logged out successfully.");
        await loadSlots();
    } catch (error) {
        showMessage(error.message);
    }
});

async function loadBookings() {
    if (!currentUser) {
        bookingsList.textContent = "Please login to view your bookings.";
        return;
    }

    try {
        const data = await api("/api/bookings/mine");
        bookingsList.replaceChildren();

        const bookings = data.bookings || [];

        if (bookings.length === 0) {
            bookingsList.textContent = "You have no bookings yet.";
            return;
        }

        bookings.forEach(booking => {
            const item = document.createElement("li");
            const bookingId = booking.id ?? booking.booking_id;

            item.textContent =
                "Booking #" + bookingId + " | " +
                (booking.court_name || "Court") + " | " +
                (booking.play_date ?? booking.date ?? "") + " | " +
                money(booking.amount) + " | " + booking.status;

            if (booking.status === "booked") {
                const cancelButton = document.createElement("button");
                cancelButton.type = "button";
                cancelButton.textContent = "Cancel";
                cancelButton.addEventListener("click", () => {
                    cancelBooking(bookingId);
                });
                item.appendChild(cancelButton);
            }

            bookingsList.appendChild(item);
        });
    } catch (error) {
        bookingsList.textContent = error.message;
    }
}

async function cancelBooking(bookingId) {
    try {
        const data = await api(
            "/api/bookings/" + bookingId + "/cancel",
            { method: "POST" }
        );

        showMessage(data.message || "Booking cancelled successfully.");
        await loadBookings();
        await loadSlots();
    } catch (error) {
        showMessage(error.message);
    }
}

bookBtn.addEventListener("click", async () => {
    if (!currentUser) {
        showMessage("Please login before booking.");
        return;
    }

    if (selectedHour === null) {
        showMessage("Please select an available time slot.");
        return;
    }

    try {
        bookBtn.disabled = true;
        showMessage("Processing your booking...");

        const data = await api("/api/bookings", {
            method: "POST",
            body: JSON.stringify({
                court_id: Number(courtSelect.value),
                date: dateInput.value,
                start_hour: selectedHour,
                hours: Number(hoursSelect.value)
            })
        });

        const bookingId = data.booking_id ?? data.booking?.id;
        const amount = data.amount ?? data.booking?.amount;

        showMessage("Booked! Booking #" + bookingId + " – " + money(amount));

        selectedHour = null;
        await updateQuote();
        await loadSlots();
        await loadBookings();
    } catch (error) {
        showMessage(error.message);
    } finally {
        bookBtn.disabled = false;
    }
});

courtSelect.addEventListener("change", loadSlots);
dateInput.addEventListener("change", loadSlots);
hoursSelect.addEventListener("change", updateQuote);

dateInput.value = typeof todayISO === "function"
    ? todayISO()
    : new Date().toISOString().slice(0, 10);

async function startApp() {
    await loadCourts();
    await checkLogin();
}

startApp();
