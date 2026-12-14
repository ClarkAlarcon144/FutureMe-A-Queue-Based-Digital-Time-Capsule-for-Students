const imageInput = document.getElementById('image-content');
const imagePreview = document.getElementById('image-preview');

imageInput.addEventListener('change', function () {
    imagePreview.innerHTML = '';

    const files = Array.from(this.files);

    files.forEach(file => {
        if (!file.type.startsWith('image/')) return;

        const previewItem = document.createElement('div');
        previewItem.classList.add('image-preview-item');

        const img = document.createElement('img');
        const imageURL = URL.createObjectURL(file);

        img.src = imageURL;
        img.alt = file.name;

        img.onload = () => URL.revokeObjectURL(imageURL);

        previewItem.appendChild(img);
        imagePreview.appendChild(previewItem);
    });
});

const lightbox = document.getElementById('image-lightbox');
const lightboxImage = document.getElementById('lightbox-image');
const closeLightbox = document.getElementById('close-lightbox');

imagePreview.addEventListener('click', function (event) {
    const clickedImage = event.target.closest('img');

    if (!clickedImage) return;

    lightboxImage.src = clickedImage.src;
    lightbox.classList.add('active');
});

closeLightbox.addEventListener('click', function () {
    lightbox.classList.remove('active');
    lightboxImage.src = '';
});

lightbox.addEventListener('click', function (event) {
    if (event.target === lightbox) {
        lightbox.classList.remove('active');
        lightboxImage.src = '';
    }
});