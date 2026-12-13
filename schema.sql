-- ============================================================
-- База данных для системы заказов обувного магазина ООО «Обувь»
-- ============================================================

-- Создаем базу данных (если ещё не существует)
CREATE DATABASE IF NOT EXISTS shoe_shop1 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE shoe_shop1;

-- ============================================================
-- 1. Таблица ролей
-- ============================================================
CREATE TABLE IF NOT EXISTS roles (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(50) NOT NULL UNIQUE
);

-- ============================================================
-- 2. Таблица пользователей
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    last_name VARCHAR(100) NOT NULL,
    first_name VARCHAR(100) NOT NULL,
    middle_name VARCHAR(100),
    login VARCHAR(50) NOT NULL UNIQUE,
    role_id INT NOT NULL,
    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE RESTRICT
);

-- ============================================================
-- 3. Таблица категорий товаров
-- ============================================================
CREATE TABLE IF NOT EXISTS categories (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

-- ============================================================
-- 4. Таблица производителей
-- ============================================================
CREATE TABLE IF NOT EXISTS manufacturers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE
);

-- ============================================================
-- 5. Таблица размеров обуви
-- ============================================================
CREATE TABLE IF NOT EXISTS sizes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    value VARCHAR(10) NOT NULL UNIQUE
);

-- ============================================================
-- 6. Таблица товаров
-- ============================================================
CREATE TABLE IF NOT EXISTS products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    category_id INT NOT NULL,
    manufacturer_id INT NOT NULL,
    name VARCHAR(200) NOT NULL,
    photo VARCHAR(255),
    description TEXT,
    composition VARCHAR(500),
    price DECIMAL(10, 2) NOT NULL DEFAULT 0,
    FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT,
    FOREIGN KEY (manufacturer_id) REFERENCES manufacturers(id) ON DELETE RESTRICT
);

-- ============================================================
-- 7. Таблица остатков на складе (товар + размер)
-- ============================================================
CREATE TABLE IF NOT EXISTS stock_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    product_id INT NOT NULL,
    size_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 0,
    UNIQUE KEY unique_product_size (product_id, size_id),
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    FOREIGN KEY (size_id) REFERENCES sizes(id) ON DELETE RESTRICT
);

-- ============================================================
-- 8. Таблица заказов
-- ============================================================
CREATE TABLE IF NOT EXISTS orders (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_number INT NOT NULL UNIQUE,
    order_date DATE NOT NULL,
    user_id INT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE RESTRICT
);

-- ============================================================
-- 9. Таблица позиций заказа
-- ============================================================
CREATE TABLE IF NOT EXISTS order_items (
    id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    product_id INT NOT NULL,
    size_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE RESTRICT,
    FOREIGN KEY (size_id) REFERENCES sizes(id) ON DELETE RESTRICT
);

-- ============================================================
-- НАЧАЛЬНЫЕ ДАННЫЕ
-- ============================================================

-- Роли
INSERT INTO roles (name) VALUES
    ('Гость'),
    ('Клиент'),
    ('Менеджер'),
    ('Администратор');

-- Пользователи (паролей нет — авторизация строго по логину)
INSERT INTO users (last_name, first_name, middle_name, login, role_id) VALUES
    ('Иванов', 'Иван', 'Иванович', 'client1', 2),
    ('Петрова', 'Мария', 'Сергеевна', 'client2', 2),
    ('Сидоров', 'Алексей', 'Петрович', 'manager1', 3),
    ('Козлова', 'Анна', 'Викторовна', 'admin1', 4);

-- Категории товаров
INSERT INTO categories (name) VALUES
    ('Мужская обувь'),
    ('Женская обувь'),
    ('Детская обувь'),
    ('Спортивная обувь');

-- Производители
INSERT INTO manufacturers (name) VALUES
    ('ООО «Обувь»'),
    ('Respect'),
    ('Ecco'),
    ('Nike'),
    ('Adidas');

-- Размеры обуви
INSERT INTO sizes (value) VALUES
    ('35'), ('36'), ('37'), ('38'), ('39'),
    ('40'), ('41'), ('42'), ('43'), ('44'), ('45');

-- Товары
INSERT INTO products (category_id, manufacturer_id, name, photo, description, composition, price) VALUES
    (1, 1, 'Ботинки мужские классические', 'boots_men_1.png', 'Классические мужские ботинки из натуральной кожи', 'Кожа натуральная, подкладка — текстиль', 5990.00),
    (1, 2, 'Туфли мужские Respect', 'shoes_men_2.png', 'Элегантные туфли для делового стиля', 'Кожа натуральная, подошва — ТЭП', 7490.00),
    (2, 3, 'Ботильоны женские Ecco', 'boots_women_1.png', 'Стильные ботильоны на небольшом каблуке', 'Кожа натуральная, подкладка — натуральная кожа', 8990.00),
    (2, 1, 'Балетки женские', 'shoes_women_2.png', 'Лёгкие балетки на каждый день', 'Искусственная кожа, текстиль', 2990.00),
    (3, 1, 'Кроссовки детские', 'shoes_kids_1.png', 'Яркие кроссовки для активных детей', 'Текстиль, резиновая подошва', 2490.00),
    (4, 4, 'Кроссовки Nike Air Max', 'shoes_sport_1.png', 'Спортивные кроссовки с амортизацией', 'Текстиль, сетка, резиновая подошва', 9990.00),
    (4, 5, 'Кроссовки Adidas Ultraboost', 'shoes_sport_2.png', 'Беговые кроссовки с технологией Boost', 'Primeknit, резиновая подошва Continental', 12990.00);

-- Остатки на складе (товар + размер + количество)
INSERT INTO stock_items (product_id, size_id, quantity) VALUES
    -- Ботинки мужские классические (product_id = 1)
    (1, 6, 10),  -- размер 40
    (1, 7, 15),  -- размер 41
    (1, 8, 12),  -- размер 42
    (1, 9, 8),   -- размер 43
    (1, 10, 5),  -- размер 44

    -- Туфли мужские Respect (product_id = 2)
    (2, 6, 7),
    (2, 7, 10),
    (2, 8, 9),
    (2, 9, 6),

    -- Ботильоны женские Ecco (product_id = 3)
    (3, 2, 8),   -- размер 36
    (3, 3, 12),  -- размер 37
    (3, 4, 10),  -- размер 38
    (3, 5, 7),   -- размер 39

    -- Балетки женские (product_id = 4)
    (4, 2, 15),
    (4, 3, 20),
    (4, 4, 18),
    (4, 5, 10),

    -- Кроссовки детские (product_id = 5)
    (5, 1, 10),  -- размер 35
    (5, 2, 12),
    (5, 3, 8),

    -- Кроссовки Nike Air Max (product_id = 6)
    (6, 6, 5),
    (6, 7, 8),
    (6, 8, 10),
    (6, 9, 7),
    (6, 10, 4),

    -- Кроссовки Adidas Ultraboost (product_id = 7)
    (7, 6, 3),
    (7, 7, 6),
    (7, 8, 8),
    (7, 9, 5);

-- Тестовые заказы (для проверки отображения списка)
INSERT INTO orders (order_number, order_date, user_id) VALUES
    (1, '2026-12-01', 1),  -- Иванов Иван Иванович
    (2, '2026-12-05', 2);  -- Петрова Мария Сергеевна

-- Позиции первого заказа
INSERT INTO order_items (order_id, product_id, size_id, quantity) VALUES
    (1, 1, 7, 1),  -- Ботинки мужские, размер 41, 1 пара
    (1, 6, 8, 2);  -- Кроссовки Nike, размер 42, 2 пары

-- Позиции второго заказа
INSERT INTO order_items (order_id, product_id, size_id, quantity) VALUES
    (2, 3, 3, 1),  -- Ботильоны Ecco, размер 37, 1 пара
    (2, 4, 4, 2);  -- Балетки женские, размер 38, 2 пары