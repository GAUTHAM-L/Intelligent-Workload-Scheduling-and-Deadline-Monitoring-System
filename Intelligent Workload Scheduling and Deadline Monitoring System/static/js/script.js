document.addEventListener("DOMContentLoaded", function () {
    // Mobile sidebar toggle
    const sidebar = document.getElementById("appSidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const toggleBtn = document.getElementById("sidebarToggleBtn");

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove("open");
        if (backdrop) backdrop.classList.remove("show");
    }

    if (toggleBtn && sidebar && backdrop) {
        toggleBtn.addEventListener("click", function () {
            sidebar.classList.toggle("open");
            backdrop.classList.toggle("show");
        });
        backdrop.addEventListener("click", closeSidebar);
    }

    // Auto-calculate available hours when start/end time changes on Settings page
    const startInput = document.getElementById("work_start_time");
    const endInput = document.getElementById("work_end_time");
    const hoursInput = document.getElementById("available_hours");
    const syncHint = document.getElementById("hoursSyncHint");

    if (startInput && endInput && hoursInput) {
        function updateHoursHint() {
            const [sh, sm] = startInput.value.split(":").map(Number);
            const [eh, em] = endInput.value.split(":").map(Number);
            if (!isNaN(sh) && !isNaN(eh)) {
                const diff = ((eh * 60 + em) - (sh * 60 + sm)) / 60;
                if (diff > 0 && syncHint) {
                    syncHint.textContent = `Working window span: ${diff.toFixed(1)} hours`;
                }
            }
        }
        startInput.addEventListener("change", updateHoursHint);
        endInput.addEventListener("change", updateHoursHint);
        updateHoursHint();
    }
});
