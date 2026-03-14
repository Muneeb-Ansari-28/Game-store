// Cart functionality
let cart = JSON.parse(localStorage.getItem('cart')) || [];
let currentUser = null;

// Initialize cart on page load
document.addEventListener('DOMContentLoaded', function() {
    // Check current user
    checkCurrentUser();
    
    updateCartCount();
    const cartItems = document.getElementById('cartItems');
    if (cartItems) {
        updateCart();
    }

    // Register form validation
    const registerForm = document.getElementById('registerForm');
    if (registerForm) {
        registerForm.addEventListener('submit', function(e) {
            const password = document.getElementById('password').value;
            const confirmPassword = document.getElementById('confirm_password').value;

            if (password !== confirmPassword) {
                e.preventDefault();
                showNotification('Passwords do not match!', 'danger');
            }
        });
    }
    
    // Login form - Clear cart when logging in
    const loginForm = document.getElementById('loginForm');
    if (loginForm) {
        loginForm.addEventListener('submit', function() {
            // We'll clear the cart when a user logs in
            // This prevents seeing items from other users
            localStorage.removeItem('cart');
        });
    }
    
    // Logout link - Clear cart when logging out
    const logoutLink = document.querySelector('a[href="/logout"]');
    if (logoutLink) {
        logoutLink.addEventListener('click', function() {
            localStorage.removeItem('cart');
        });
    }
});

// Check current user and update cart accordingly
function checkCurrentUser() {
    fetch('/api/user/status')
        .then(response => {
            if (response.ok) {
                return response.json();
            } else {
                // Not logged in
                return { status: 'not_authenticated' };
            }
        })
        .then(data => {
            if (data.status === 'authenticated') {
                // If a new user logged in, clear the cart that might belong to someone else
                if (currentUser !== data.username) {
                    if (currentUser !== null) {
                        // Only clear if switching users (not on first load)
                        localStorage.removeItem('cart');
                        cart = [];
                        updateCart();
                        updateCartCount();
                    }
                    currentUser = data.username;
                }
            } else {
                currentUser = null;
            }
        })
        .catch(error => {
            console.error('Error checking user status:', error);
        });
}

function addToCart(gameId) {
    showNotification('Adding to cart...', 'info');
    
    // First, check inventory
    fetch(`/api/games/${gameId}`)
        .then(response => {
            if (!response.ok) {
                throw new Error('Network response was not ok');
            }
            return response.json();
        })
        .then(game => {
            console.log('Game data received:', game);
            
            // Check inventory
            return fetch(`/api/inventory/${gameId}`)
                .then(response => {
                    if (!response.ok) {
                        throw new Error('Could not check inventory');
                    }
                    return response.json();
                })
                .then(inventory => {
                    const existingItem = cart.find(item => item.id === gameId);
                    const currentQuantity = existingItem ? existingItem.quantity : 0;
                    
                    // Check if adding one more would exceed inventory
                    if (currentQuantity + 1 > inventory.stock_quantity) {
                        showNotification(`Sorry, only ${inventory.stock_quantity} units available in stock.`, 'warning');
                        return;
                    }
                    
                    if (existingItem) {
                        existingItem.quantity += 1;
                        showNotification(`Increased ${game.title} quantity in cart!`, 'success');
                    } else {
                        cart.push({
                            id: gameId,
                            title: game.title,
                            price: game.price,
                            quantity: 1,
                            max_quantity: inventory.stock_quantity
                        });
                        showNotification(`${game.title} added to cart!`, 'success');
                    }
                    
                    localStorage.setItem('cart', JSON.stringify(cart));
                    updateCart();
                    updateCartCount();
                });
        })
        .catch(error => {
            console.error('Error adding to cart:', error);
            showNotification('Failed to add item to cart. Please try again.', 'danger');
        });
}

function removeFromCart(gameId) {
    const item = cart.find(item => item.id === gameId);
    if (item) {
        const title = item.title;
        cart = cart.filter(item => item.id !== gameId);
        localStorage.setItem('cart', JSON.stringify(cart));
        updateCart();
        updateCartCount();
        showNotification(`${title} removed from cart!`, 'success');
    }
}

function updateCart() {
    const cartItems = document.getElementById('cartItems');
    if (!cartItems) return;
    
    if (cart.length === 0) {
        cartItems.innerHTML = `
            <div class="alert alert-info">
                Your cart is empty. <a href="/" class="alert-link">Continue shopping</a>
            </div>
        `;
        updateTotals();
        return;
    }
    
    cartItems.innerHTML = cart.map(item => `
        <div class="card mb-3">
            <div class="card-body">
                <div class="row align-items-center">
                    <div class="col">
                        <h5 class="card-title">${item.title}</h5>
                        <p class="card-text text-muted">$${item.price.toFixed(2)}</p>
                    </div>
                    <div class="col-auto">
                        <div class="input-group" style="width: 120px;">
                            <button class="btn btn-outline-secondary" onclick="updateQuantity(${item.id}, ${item.quantity - 1})">-</button>
                            <input type="text" class="form-control text-center" value="${item.quantity}" readonly>
                            <button class="btn btn-outline-secondary" onclick="updateQuantity(${item.id}, ${item.quantity + 1})">+</button>
                        </div>
                    </div>
                    <div class="col-auto">
                        <span class="fw-bold">$${(item.price * item.quantity).toFixed(2)}</span>
                    </div>
                    <div class="col-auto">
                        <button class="btn btn-danger" onclick="removeFromCart(${item.id})">
                            <i class="bi bi-trash"></i> Remove
                        </button>
                    </div>
                </div>
            </div>
        </div>
    `).join('');

    updateTotals();
}

function updateQuantity(gameId, newQuantity) {
    if (newQuantity < 1) {
        removeFromCart(gameId);
        return;
    }
    
    const item = cart.find(item => item.id === gameId);
    if (item) {
        // Check inventory before updating quantity
        fetch(`/api/inventory/${gameId}`)
            .then(response => {
                if (!response.ok) {
                    throw new Error('Could not check inventory');
                }
                return response.json();
            })
            .then(inventory => {
                if (newQuantity > inventory.stock_quantity) {
                    showNotification(`Sorry, only ${inventory.stock_quantity} units available in stock.`, 'warning');
                    return;
                }
                
                item.quantity = newQuantity;
                localStorage.setItem('cart', JSON.stringify(cart));
                updateCart();
                updateCartCount();
                showNotification(`Updated ${item.title} quantity to ${newQuantity}`, 'success');
            })
            .catch(error => {
                console.error('Error checking inventory:', error);
                showNotification('Failed to update quantity. Please try again.', 'danger');
            });
    }
}

function updateTotals() {
    const subtotal = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    const tax = subtotal * 0.1;
    const total = subtotal + tax;

    const subtotalElement = document.getElementById('subtotal');
    const taxElement = document.getElementById('tax');
    const totalElement = document.getElementById('total');
    
    if (subtotalElement) subtotalElement.textContent = `$${subtotal.toFixed(2)}`;
    if (taxElement) taxElement.textContent = `$${tax.toFixed(2)}`;
    if (totalElement) totalElement.textContent = `$${total.toFixed(2)}`;
}

function updateCartCount() {
    const cartCount = cart.reduce((count, item) => count + item.quantity, 0);
    const cartNav = document.querySelector('.nav-link[href="/cart"]');
    if (cartNav) {
        if (cartCount > 0) {
            cartNav.innerHTML = `Cart <span class="badge bg-danger">${cartCount}</span>`;
        } else {
            cartNav.innerHTML = 'Cart';
        }
    }
}

function checkout() {
    if (cart.length === 0) {
        showNotification('Your cart is empty!', 'warning');
        return;
    }

    // Check if user is logged in
    fetch('/api/user/status')
        .then(response => {
            if (!response.ok) {
                showNotification('Please log in to checkout', 'warning');
                window.location.href = '/login';
                return;
            }
            
            // Show shipping address form
            const cartContainer = document.getElementById('cartItems').parentNode;
            cartContainer.innerHTML = `
                <div class="card mb-4">
                    <div class="card-body">
                        <h5 class="card-title">Shipping Information</h5>
                        <form id="shippingForm">
                            <div class="mb-3">
                                <label for="address" class="form-label">Address</label>
                                <input type="text" class="form-control" id="address" required>
                            </div>
                            <div class="mb-3">
                                <label for="city" class="form-label">City</label>
                                <input type="text" class="form-control" id="city" required>
                            </div>
                            <div class="row mb-3">
                                <div class="col">
                                    <label for="state" class="form-label">State</label>
                                    <input type="text" class="form-control" id="state" required>
                                </div>
                                <div class="col">
                                    <label for="zip" class="form-label">Zip Code</label>
                                    <input type="text" class="form-control" id="zip" required>
                                </div>
                            </div>
                            <div class="d-grid">
                                <button type="button" class="btn btn-primary" onclick="processOrder()">Complete Order</button>
                            </div>
                        </form>
                    </div>
                </div>
            `;
        })
        .catch(error => {
            console.error('Error:', error);
            showNotification('An error occurred', 'danger');
        });
}

function processOrder() {
    const address = document.getElementById('address').value;
    const city = document.getElementById('city').value;
    const state = document.getElementById('state').value;
    const zip = document.getElementById('zip').value;
    
    if (!address || !city || !state || !zip) {
        showNotification('Please fill in all shipping information', 'warning');
        return;
    }
    
    const shippingAddress = `${address}, ${city}, ${state} ${zip}`;
    const subtotal = cart.reduce((sum, item) => sum + (item.price * item.quantity), 0);
    const tax = subtotal * 0.1;
    const total = subtotal + tax;
    
    // Show loading message
    showNotification('Processing your order...', 'info');
    
    fetch('/api/checkout', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            items: cart,
            total: total,
            shipping_address: shippingAddress
        })
    })
    .then(response => {
        if (!response.ok) {
            return response.json().then(errorData => {
                throw errorData;
            });
        }
        return response.json();
    })
    .then(data => {
        // Clear cart
        cart = [];
        localStorage.removeItem('cart');
        
        showNotification('Order placed successfully!', 'success');
        window.location.href = '/';
    })
    .catch(error => {
        console.error('Error:', error);
        
        // Handle insufficient stock error specifically
        if (error && error.error === "Insufficient stock for some items") {
            let errorMessage = 'Some items in your cart are out of stock or have insufficient quantity:<br><ul>';
            
            error.items.forEach(item => {
                errorMessage += `<li>${item.title}: Requested ${item.requested}, but only ${item.available} available</li>`;
                
                // Update cart item quantities to match available stock
                const cartItem = cart.find(i => i.id === item.game_id);
                if (cartItem && item.available > 0) {
                    cartItem.quantity = item.available;
                } else if (cartItem && item.available === 0) {
                    // Remove item if no stock
                    cart = cart.filter(i => i.id !== item.game_id);
                }
            });
            
            errorMessage += '</ul>Your cart has been updated with available quantities.';
            localStorage.setItem('cart', JSON.stringify(cart));
            updateCart();
            updateCartCount();
            
            showNotification(errorMessage, 'warning');
        } else {
            showNotification('Failed to process order. Please try again.', 'danger');
        }
    });
}

// Notification system
function showNotification(message, type = 'success') {
    // Remove any existing notifications
    const existingNotifications = document.querySelectorAll('.notification');
    existingNotifications.forEach(notification => notification.remove());
    
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} notification position-fixed`;
    notification.style.top = '20px';
    notification.style.right = '20px';
    notification.style.zIndex = '1050';
    notification.style.maxWidth = '300px';
    notification.style.boxShadow = '0 4px 8px rgba(0, 0, 0, 0.1)';
    notification.innerHTML = message;
    
    document.body.appendChild(notification);

    // Add fade-in effect
    notification.style.opacity = '0';
    notification.style.transition = 'opacity 0.3s ease-in-out';
    
    setTimeout(() => {
        notification.style.opacity = '1';
    }, 10);

    // Auto-dismiss after 3 seconds
    setTimeout(() => {
        notification.style.opacity = '0';
        setTimeout(() => {
            notification.remove();
        }, 300);
    }, 3000);
}

// Add a clear cart function
function clearCart() {
    cart = [];
    localStorage.removeItem('cart');
    updateCart();
    updateCartCount();
    showNotification('Cart has been cleared', 'success');
} 