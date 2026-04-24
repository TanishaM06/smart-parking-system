// Dashboard specific logic
function confirmBooking(slotId) {
    if(confirm(`Do you want to proceed with booking Slot #${slotId}?`)) {
        window.location.href = `/book/${slotId}`;
    }
}
