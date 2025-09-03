
// Bootstrap 5 validation (Constraint Validation API)
(() => {
  const form = document.querySelector('form.needs-validation');
  form.addEventListener('submit', (e) => {
    if (!form.checkValidity()) {
      e.preventDefault();
      e.stopPropagation();
    }
    form.classList.add('was-validated');
  }, false);
})();

// Dynamic authors (array-style names)
let authorCount = 1;
document.getElementById('addAuthorBtn').addEventListener('click', () => {
  if (authorCount >= 7) return;
  const container = document.getElementById('authorFields');
  const idx = authorCount;

  const wrapper = document.createElement('div');
  wrapper.className = 'row g-3 mt-2 author-entry';
  wrapper.innerHTML = `
    <div class="col-md-3">
      <label class="form-label" for="author_name_${idx}">Name</label>
      <input id="author_name_${idx}" name="author_name[]" type="text" class="form-control" placeholder="Full name" required>
      <div class="invalid-feedback">Enter author name.</div>
    </div>
    <div class="col-md-3">
      <label class="form-label" for="author_email_${idx}">Email</label>
      <input id="author_email_${idx}" name="author_email[]" type="email" class="form-control" placeholder="[email protected]" required>
      <div class="invalid-feedback">Enter a valid email.</div>
    </div>
    <div class="col-md-3">
      <label class="form-label" for="author_mobile_${idx}">Mobile</label>
      <input id="author_mobile_${idx}" name="author_mobile[]" type="tel" inputmode="tel" class="form-control" placeholder="+91 98765 43210">
      <div class="invalid-feedback">Enter a valid phone (optional).</div>
    </div>
    <div class="col-md-2">
      <label class="form-label" for="author_institute_${idx}">Institute</label>
      <input id="author_institute_${idx}" name="author_institute[]" type="text" class="form-control" placeholder="Affiliation" required>
      <div class="invalid-feedback">Enter institute.</div>
    </div>
    <div class="col-md-1 d-flex align-items-end">
      <button type="button" class="btn btn-sm btn-danger w-100" onclick="this.closest('.author-entry').remove();">Delete</button>
    </div>
  `;
  container.appendChild(wrapper);
  authorCount++;
});
