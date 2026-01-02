document.addEventListener('DOMContentLoaded', function() {
    const checkboxes = document.querySelectorAll('.item-checkbox');
    const selectedItemsDiv = document.getElementById('selectedItems');
    const subtotalSpan = document.getElementById('subtotal');
    const totalSpan = document.getElementById('total');
    const hiddenInputs = document.getElementById('hiddenInputs');

    const DELIVERY_FEE = 50.00;

    checkboxes.forEach(checkbox => {
        checkbox.addEventListener('change', updateOrder);
    });

    function updateOrder() {
        const selected = Array.from(checkboxes).filter(cb => cb.checked);
        selectedItemsDiv.innerHTML = '';
        hiddenInputs.innerHTML = '';

        let subtotal = 0;
        selected.forEach(cb => {
            const price = parseFloat(cb.dataset.price);
            const name = cb.dataset.name;
            const id = cb.dataset.id;

            subtotal += price;

            const div = document.createElement('div');
            div.className = 'selected-item';
            div.innerHTML = `<span>${name}</span><span>₹${price.toFixed(2)}</span>`;
            selectedItemsDiv.appendChild(div);

            const input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'items[]';
            input.value = id;
            hiddenInputs.appendChild(input);

            const qtyInput = document.createElement('input');
            qtyInput.type = 'hidden';
            qtyInput.name = 'quantities[]';
            qtyInput.value = 1;
            hiddenInputs.appendChild(qtyInput);
        });

        const total = subtotal + DELIVERY_FEE;
        subtotalSpan.textContent = `₹${subtotal.toFixed(2)}`;
        totalSpan.textContent = `₹${total.toFixed(2)}`;
    }
});
