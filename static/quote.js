
function slotLabel(hour) {
    const value = String(hour).padStart(2, "0");
    return value + ":00";
}

function todayISO() {
    const parts = new Intl.DateTimeFormat("en-IN", {
        timeZone: "Asia/Kolkata",
        year: "numeric",
        month: "2-digit",
        day: "2-digit"
    }).formatToParts(new Date());

    const year = parts.find(p => p.type === "year").value;
    const month = parts.find(p => p.type === "month").value;
    const day = parts.find(p => p.type === "day").value;

    return `${year}-${month}-${day}`;
}

function formatRupees(amount) {
    return "?" + Number(amount).toLocaleString("en-IN");
}
