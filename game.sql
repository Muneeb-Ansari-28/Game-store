create database game;
use game;

-- Users Table
CREATE TABLE Users (
    user_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    first_name VARCHAR(50),
    last_name VARCHAR(50),
    role ENUM('customer', 'admin') NOT NULL DEFAULT 'customer',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Games Table
CREATE TABLE Games (
    game_id INT PRIMARY KEY AUTO_INCREMENT,
    title VARCHAR(100) NOT NULL,
    description TEXT,
    price DECIMAL(10, 2) NOT NULL,
    genre VARCHAR(50) NOT NULL,
    platform ENUM('PC', 'PlayStation', 'Xbox', 'Nintendo Switch', 'Mobile') NOT NULL,
    release_date DATE,
    developer VARCHAR(100),
    publisher VARCHAR(100),
    image_url VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
);

-- Orders Table
CREATE TABLE Orders (
    order_id INT PRIMARY KEY AUTO_INCREMENT,
    user_id INT NOT NULL,
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    total_amount DECIMAL(10, 2) NOT NULL,
    status ENUM('pending', 'processing', 'shipped', 'delivered', 'cancelled') NOT NULL DEFAULT 'pending',
    shipping_address TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE
);

-- Order Items Table (to handle many-to-many relationship between Games and Orders)
CREATE TABLE Order_Items (
    order_item_id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    game_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    unit_price DECIMAL(10, 2) NOT NULL,
    FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (game_id) REFERENCES Games(game_id) ON DELETE CASCADE
);

-- Payments Table
CREATE TABLE Payments (
    payment_id INT PRIMARY KEY AUTO_INCREMENT,
    order_id INT NOT NULL,
    payment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    amount DECIMAL(10, 2) NOT NULL,
    payment_method ENUM('credit_card', 'debit_card', 'paypal', 'bank_transfer') NOT NULL,
    payment_status ENUM('pending', 'completed', 'failed', 'refunded') NOT NULL DEFAULT 'pending',
    transaction_id VARCHAR(100),
    FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE
);

-- Inventory Table
CREATE TABLE Inventory (
    inventory_id INT PRIMARY KEY AUTO_INCREMENT,
    game_id INT NOT NULL UNIQUE,
    stock_quantity INT NOT NULL DEFAULT 0,
    last_restocked DATE,
    FOREIGN KEY (game_id) REFERENCES Games(game_id) ON DELETE CASCADE
);



-- Improve search performance
CREATE INDEX idx_games_title ON Games(title);
CREATE INDEX idx_games_genre ON Games(genre);
CREATE INDEX idx_games_platform ON Games(platform);
CREATE INDEX idx_orders_user ON Orders(user_id);
CREATE INDEX idx_orders_status ON Orders(status);
CREATE INDEX idx_payments_order ON Payments(order_id);



-- View for available games (in stock)
CREATE VIEW Available_Games AS
SELECT g.game_id, g.title, g.price, g.genre, g.platform, i.stock_quantity
FROM Games g
JOIN Inventory i ON g.game_id = i.game_id
WHERE i.stock_quantity > 0;

-- View for order details
CREATE VIEW Order_Details AS
SELECT 
    o.order_id, 
    u.username, 
    u.email, 
    o.order_date, 
    o.total_amount, 
    o.status AS order_status,
    p.payment_method,
    p.payment_status,
    COUNT(oi.order_item_id) AS item_count
FROM Orders o
JOIN Users u ON o.user_id = u.user_id
LEFT JOIN Payments p ON o.order_id = p.order_id
LEFT JOIN Order_Items oi ON o.order_id = oi.order_id
GROUP BY o.order_id;

-- View for sales by game
CREATE VIEW Game_Sales AS
SELECT 
    g.game_id,
    g.title,
    g.genre,
    g.platform,
    COUNT(oi.order_item_id) AS units_sold,
    SUM(oi.quantity * oi.unit_price) AS total_revenue
FROM Games g
LEFT JOIN Order_Items oi ON g.game_id = oi.game_id
LEFT JOIN Orders o ON oi.order_id = o.order_id
WHERE o.status != 'cancelled' OR o.status IS NULL
GROUP BY g.game_id;



-- Trigger to update inventory when an order is placed
DELIMITER //
CREATE TRIGGER after_order_item_insert
AFTER INSERT ON Order_Items
FOR EACH ROW
BEGIN
    UPDATE Inventory 
    SET stock_quantity = stock_quantity - NEW.quantity
    WHERE game_id = NEW.game_id;
END//
DELIMITER ;

-- Trigger to update inventory when an order is cancelled
DELIMITER //
CREATE TRIGGER after_order_cancelled
AFTER UPDATE ON Orders
FOR EACH ROW
BEGIN
    IF NEW.status = 'cancelled' AND OLD.status != 'cancelled' THEN
        UPDATE Inventory i
        JOIN Order_Items oi ON i.game_id = oi.game_id
        SET i.stock_quantity = i.stock_quantity + oi.quantity
        WHERE oi.order_id = NEW.order_id;
    END IF;
END//
DELIMITER ;

-- Trigger to calculate order total when items are added
DELIMITER //
CREATE TRIGGER before_order_item_insert
BEFORE INSERT ON Order_Items
FOR EACH ROW
BEGIN
    -- Set the unit price from the current game price
    SET NEW.unit_price = (SELECT price FROM Games WHERE game_id = NEW.game_id);
    
    -- Update the order total amount
    UPDATE Orders
    SET total_amount = total_amount + (NEW.unit_price * NEW.quantity)
    WHERE order_id = NEW.order_id;
END//
DELIMITER ;



select * from Games;
select * from users;
select * from orders;
select * from order_items;
select * from inventory;
select * from payments;