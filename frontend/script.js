/* =========================================
   CONFIGURATION
   ========================================= */
// API_BASE auto-detects environment: local dev vs production on Netlify
const API_BASE = (window.location.hostname === '127.0.0.1' || window.location.hostname === 'localhost')
    ? 'http://127.0.0.1:5000'
    : window.BACKEND_URL || 'https://your-app.onrender.com'; // <-- Update after Render deployment

/* =========================================
   1. VISUALS & ANIMATIONS
   ========================================= */
const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
        if (entry.isIntersecting) {
            const delay = parseFloat(entry.target.getAttribute('data-delay')) || 0;
            entry.target.style.transitionDelay = `${delay}s`;
            entry.target.classList.add('show');
        }
    });
}, { threshold: 0.1 });

const hiddenElements = document.querySelectorAll('.hidden');
hiddenElements.forEach((el) => observer.observe(el));


/* =========================================
   2. CRAFT BURGER UI LOGIC
   ========================================= */
function updateBurgerSummary() {
    const builderOptions = document.querySelectorAll('.builder-options input');
    const ingredientList = document.getElementById('ingredient-list');
    const totalPriceElement = document.getElementById('total-price-summary');
    const burgerImage = document.getElementById('base-burger-img');

    let totalPrice = 0;
    let itemsHtml = '';

    if (ingredientList) ingredientList.innerHTML = '';
    if (burgerImage) burgerImage.classList.remove('animate-scale');

    builderOptions.forEach(input => {
        if (input.checked) {
            const price = parseInt(input.getAttribute('data-price')) || 0;
            totalPrice += price;
            itemsHtml += `<li class="added"><span>${input.value}</span><span>Rs ${price}</span></li>`;
        }
    });

    if (ingredientList) setTimeout(() => { ingredientList.innerHTML = itemsHtml; }, 10);
    if (totalPriceElement) totalPriceElement.textContent = `Rs ${totalPrice}`;

    if (burgerImage) {
        burgerImage.classList.add('animate-scale');
        setTimeout(() => burgerImage.classList.remove('animate-scale'), 300);
    }
}

function updateCraftTotal() {
    const craftSection = document.getElementById("craft");
    if (!craftSection) return;

    const bun = craftSection.querySelector("input[name='bun']:checked");
    const patty = craftSection.querySelector("input[name='patty']:checked");
    const addons = [...craftSection.querySelectorAll("input[name='addon']:checked")];

    if (!bun || !patty) {
        const totalEl = document.getElementById("total-price");
        if (totalEl) totalEl.innerText = "Rs 0";
        return;
    }

    let total = parseInt(bun.dataset.price) + parseInt(patty.dataset.price);
    addons.forEach(a => total += parseInt(a.dataset.price));

    const totalEl = document.getElementById("total-price");
    if (totalEl) totalEl.innerText = "Rs " + total;
}


/* =========================================
   3. CART MANAGEMENT
   ========================================= */
function getCart() {
    return JSON.parse(localStorage.getItem('cartItems')) || [];
}

function saveCart(cart) {
    localStorage.setItem('cartItems', JSON.stringify(cart));
    updateCartCount();
}

function addToCart(item) {
    const cart = getCart();
    const existing = cart.find(i => i.menu_item_id === item.menu_item_id && i.name === item.name);

    if (existing) {
        existing.qty = (existing.qty || 1) + 1;
    } else {
        cart.push({
            menu_item_id: item.menu_item_id,
            name: item.name,
            price: parseFloat(item.price),
            qty: item.qty || 1,
            img: item.img || null
        });
    }
    saveCart(cart);
    // Commented out alert to prevent spam, but logic works
    // alert(`Added ${item.name} to cart!`);
}

function updateCartCount() {
    const count = getCart().reduce((sum, item) => sum + (item.qty || 1), 0);
    document.querySelectorAll('#cart-count').forEach(el => el.innerText = count);
}

function removeCartItem(index) {
    const cart = getCart();
    cart.splice(index, 1);
    saveCart(cart);
    renderCheckoutSummary();
}


/* =========================================
   4. BACKEND INTEGRATION (Menu & Order)
   ========================================= */
async function loadMenu() {
    const grid = document.getElementById('burgers');
    if (!grid) return;

    // --- FRONTEND IMAGE FIX ---
    // This list maps your exact DB Names to Image URLs so they aren't blank
    const localImages = {
        "Zinger Burger": "https://images.unsplash.com/photo-1571091703666-be99d30009c9?ixlib=rb-4.0.3&auto=format&fit=crop&w=800&q=80",
        "Garlic Bread": "https://images.unsplash.com/photo-1573140247632-f84660f67627?auto=format&fit=crop&w=800&q=80",
        "Margherita Pizza": "https://images.unsplash.com/photo-1574071318508-1cdbab80d002?auto=format&fit=crop&w=800&q=80",
        "Chocolate Cake": "https://images.unsplash.com/photo-1578985545062-69928b1d9587?auto=format&fit=crop&w=800&q=80",
        "default": "https://via.placeholder.com/200?text=Delicious+Food"
    };

    try {
        const res = await fetch(`${API_BASE}/api/menu`);
        if (!res.ok) throw new Error("Backend error");
        const items = await res.json();

        grid.innerHTML = ''; 

        items.forEach((item, idx) => {
            const card = document.createElement('div');
            card.className = 'burger-card menu-item show';
            card.style = `--i: ${idx};`;

            // Logic: Use Local Image -> If not found, use DB Image -> If not found, use Default
            const imgUrl = localImages[item.name] || item.img || localImages["default"];

            card.innerHTML = `
                <div class="card-img">
                    <img src="${imgUrl}" alt="${item.name}">
                </div>
                <h3>${item.name}</h3>
                <p>${item.description || ''}</p>
                <span class="price">Rs ${item.price}</span>
                <button class="btn-small add-to-cart-btn">Order Now</button>
            `;

            const btn = card.querySelector('.add-to-cart-btn');
            btn.addEventListener('click', () => {
                addToCart({
                    menu_item_id: item.id,
                    name: item.name,
                    price: item.price,
                    qty: 1,
                    img: imgUrl
                });
            });

            grid.appendChild(card);
        });

    } catch (err) {
        console.error(err);
        grid.innerHTML = `<h3 style="color:white; text-align:center;">Backend not connected.</h3>`;
    }
}

async function placeOrder(e) {
    if (e) e.preventDefault();

    const cart = getCart();
    if (cart.length === 0) return alert("Cart is empty");

    const name = document.getElementById('name').value;
    const phone = document.getElementById('phone').value;
    const address = document.getElementById('address').value;

    if (!name || !phone || !address) return alert("Please fill details.");

    const btn = document.getElementById("placeOrderButton");
    btn.innerText = "Processing...";

    try {
        // 1. Create Customer
        const cRes = await fetch(`${API_BASE}/api/customers`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ first_name: name, phone: phone, address: address })
        });
        const cData = await cRes.json();

        // 2. Create Order
        const orderPayload = {
            customer_id: cData.id,
            items: cart
        };

        const oRes = await fetch(`${API_BASE}/api/orders`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(orderPayload)
        });

        if (!oRes.ok) throw new Error(await oRes.text());
        const oData = await oRes.json();

        // 3. Success
        localStorage.removeItem('cartItems');
        window.location.href = `thank-you.html?order_id=${oData.order_id}`;

    } catch (err) {
        alert("Order Error: " + err.message);
        btn.innerText = "Place Order";
    }
}

function renderCheckoutSummary() {
    const container = document.getElementById('order-summary');
    const totalEl = document.getElementById('totalAmount');
    if (!container) return;

    const cart = getCart();
    container.innerHTML = '';
    let total = 0;

    cart.forEach((item, i) => {
        total += item.price * item.qty;
        container.innerHTML += `
            <div class="order-item" style="display:flex; justify-content:space-between; margin-bottom:10px; color:#ccc; border-bottom:1px solid #444; padding-bottom:5px;">
                <span>${item.name} <small>(x${item.qty})</small></span>
                <span>Rs ${item.price * item.qty}</span>
                <button onclick="removeCartItem(${i})" style="color:red; background:none; border:none; cursor:pointer;">X</button>
            </div>`;
    });
    if (totalEl) totalEl.innerText = total;
}


/* =========================================
   5. INITIALIZATION (The Glue)
   ========================================= */
document.addEventListener('DOMContentLoaded', () => {
    updateCartCount();
    loadMenu();
    renderCheckoutSummary();

    // -- Craft Builder Listeners --
    const builderInputs = document.querySelectorAll('.builder-options input, #craft input');
    builderInputs.forEach(input => {
        input.addEventListener('change', () => {
            updateBurgerSummary();
            updateCraftTotal();
        });
    });

    // -- Craft "Add to Cart" Button --
    const craftBtn = document.getElementById("craft-add-cart");
    if (craftBtn) {
        craftBtn.addEventListener("click", () => {
            const bun = document.querySelector("input[name='bun']:checked");
            const patty = document.querySelector("input[name='patty']:checked");
            if (!bun || !patty) return alert("Select Bun & Patty!");

            const addons = [...document.querySelectorAll("input[name='addon']:checked")];
            let total = parseInt(bun.dataset.price) + parseInt(patty.dataset.price);
            addons.forEach(a => total += parseInt(a.dataset.price));

            let desc = `Custom (${bun.value}, ${patty.value})`;
            if (addons.length) desc += " + " + addons.map(a => a.value).join(", ");

            addToCart({
                menu_item_id: 1,
                name: desc,
                price: total,
                qty: 1
            });
            window.location.href = "checkout.html";
        });
    }

    // -- Place Order Button --
    const placeBtn = document.getElementById("placeOrderButton");
    if (placeBtn) {
        placeBtn.removeAttribute("onclick");
        placeBtn.addEventListener("click", placeOrder);
    }

    // --- NEW: TAB SWITCHING LOGIC (The Fix for Deals/Sides) ---
    const tabButtons = document.querySelectorAll('.tab-button');
    const tabContents = document.querySelectorAll('.tab-content');

    tabButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            // Remove active class from all
            tabButtons.forEach(b => b.classList.remove('active'));
            tabContents.forEach(c => c.classList.remove('active', 'show'));

            // Activate clicked
            btn.classList.add('active');
            const targetId = btn.getAttribute('data-tab');
            const targetContent = document.getElementById(targetId);
            if(targetContent) {
                targetContent.classList.add('active', 'show');
            }
        });
    });

    // --- INTEGRATED ADMIN MODAL LOGIC ---
    const adminModalBtn = document.getElementById('open-admin-modal');
    const adminModal = document.getElementById('login-modal');
    const closeAdminModal = document.getElementById('close-admin-modal');
    const integratedLoginForm = document.getElementById('integratedLoginForm');

    if (adminModalBtn && adminModal) {
        adminModalBtn.addEventListener('click', (e) => {
            e.preventDefault();
            adminModal.style.display = 'flex';
        });

        closeAdminModal.addEventListener('click', () => {
            adminModal.style.display = 'none';
        });

        window.addEventListener('click', (e) => {
            if (e.target === adminModal) {
                adminModal.style.display = 'none';
            }
        });

        integratedLoginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const userInput = document.getElementById('modal-username').value.trim();
            const pass = document.getElementById('modal-password').value;
            const error = document.getElementById('modal-error-msg');
            const btn = document.getElementById('modal-login-btn');

            btn.innerText = "Authorizing...";
            error.style.display = 'none';

            try {
                const res = await fetch(`${API_BASE}/api/login`, {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ username: userInput, password: pass })
                });

                if (res.ok) {
                    const data = await res.json();
                    localStorage.setItem('adminToken', data.token);
                    localStorage.setItem('adminUser', data.user);
                    window.location.href = 'dashboard.html';
                } else {
                    throw new Error("Invalid credentials");
                }
            } catch (err) {
                error.style.display = 'block';
                btn.innerText = "Login";
                const content = adminModal.querySelector('.modal-content');
                content.style.animation = 'none';
                setTimeout(() => { content.style.animation = 'popIn 0.3s ease-out forwards'; }, 10);
            }
        });
    }
});