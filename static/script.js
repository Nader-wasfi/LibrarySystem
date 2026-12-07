
// فتح وإغلاق القائمة الجانبية

function toggleSidebar() {
    document.body.classList.toggle("sidebar-hidden");
}


// فتح النافذة المنبثقة

function openModal(id) {

    const modal = document.getElementById(id);

    if (modal) {
        modal.classList.add("show");
    }

}


// إغلاق النافذة المنبثقة

function closeModal(id) {

    const modal = document.getElementById(id);

    if (modal) {
        modal.classList.remove("show");
    }

}


// البحث داخل الجدول

function searchTable(inputId, tableId) {

    const input = document.getElementById(inputId);

    const table = document.getElementById(tableId);

    if (!input || !table) {
        return;
    }

    const search = input.value.toLowerCase().trim();

    const rows = table.querySelectorAll("tbody tr");

    rows.forEach(function (row) {

        const text = row.textContent.toLowerCase();

        row.style.display =
            text.includes(search) ? "" : "none";

    });

}


// تأكيد الحذف

function confirmDelete() {

    return confirm(
        "هل أنت متأكد من حذف هذا السجل؟"
    );

}


// تأكيد إرجاع الكتاب

function confirmReturn() {

    return confirm(
        "هل تريد تسجيل إرجاع هذا الكتاب؟"
    );

}


// إغلاق النافذة عند الضغط خارجها

window.addEventListener("click", function (event) {

    if (event.target.classList.contains("modal")) {

        event.target.classList.remove("show");

    }

});


// إغلاق النوافذ بزر Escape

document.addEventListener("keydown", function (event) {

    if (event.key === "Escape") {

        document.querySelectorAll(".modal.show")
            .forEach(function (modal) {

                modal.classList.remove("show");

            });

    }

});


// عرض التاريخ الحالي

document.addEventListener("DOMContentLoaded", function () {

    const dateElement =
        document.getElementById("current-date");

    if (dateElement) {

        dateElement.textContent =
            new Date().toLocaleDateString("ar-EG", {

                weekday: "long",
                year: "numeric",
                month: "long",
                day: "numeric"

            });

    }

});
