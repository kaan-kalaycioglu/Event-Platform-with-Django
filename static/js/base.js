const time = document.getElementById('time');
const date = document.getElementById('date');

function changeTheme() {
    var themeCheckbox = document.getElementById('themeCheckbox');
    var theme = themeCheckbox.checked ? 'light' : 'dark';

    // Save the theme in localStorage
    localStorage.setItem('theme', theme);

    // Apply the theme to the document
    document.documentElement.setAttribute('data-bs-theme', theme);
}

function initializeTheme() {
    // Get the theme from localStorage, default to 'dark' if not set
    var savedTheme = localStorage.getItem('theme') || 'dark';

    // Set the checkbox state based on the saved theme
    var themeCheckbox = document.getElementById('themeCheckbox');
    themeCheckbox.checked = (savedTheme === 'light');

    // Apply the theme to the document
    document.documentElement.setAttribute('data-bs-theme', savedTheme);
}

function updateDateTime() {
    const now = new Date();

    const day = String(now.getDate()).padStart(2, '0');
    const month = String(now.getMonth() + 1).padStart(2, '0');
    const year = now.getFullYear();

    const hours = String(now.getHours()).padStart(2, '0');
    const minutes = String(now.getMinutes()).padStart(2, '0');
    const seconds = String(now.getSeconds()).padStart(2, '0');

    const timeString = `<img src="${window.staticUrls.clockIcon}" alt="Clock Icon"> ${hours}:${minutes}:${seconds}`;
    const dateString = `<img src="${window.staticUrls.calendarIcon}" alt="Calendar Icon"> ${day}.${month}.${year}`;

    time.innerHTML = timeString;
    date.innerHTML = dateString;
}

var themeCheckbox = document.getElementById('themeCheckbox');
themeCheckbox.addEventListener('change', changeTheme);

initializeTheme();
updateDateTime();
setInterval(updateDateTime, 1000);
