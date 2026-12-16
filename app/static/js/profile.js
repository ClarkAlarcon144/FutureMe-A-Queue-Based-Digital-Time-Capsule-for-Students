// Upload as soon as a file is chosen (avatar / cover photo).
document.querySelectorAll('input[type="file"][data-autosubmit]').forEach((input) => {
    input.addEventListener('change', () => {
        if (input.files.length > 0) {
            input.form.submit();
        }
    });
});

// Esc closes the Edit Profile window.
document.addEventListener('keydown', (event) => {
    if (event.key !== 'Escape') {
        return;
    }
    const close = document.querySelector('.modal-backdrop');
    if (close) {
        window.location.href = close.href;
    }
});
