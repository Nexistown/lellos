-- depends: 0001_create_base_tables
CREATE TABLE products (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    category_id BIGINT UNSIGNED NOT NULL,
    name VARCHAR(120) NOT NULL,
    description VARCHAR(255) NULL,
    image_key VARCHAR(60) NULL,
    image_url VARCHAR(255) NULL,
    unit_price DECIMAL(8,2) NULL,
    base_price DECIMAL(8,2) NULL,
    popular TINYINT(1) NOT NULL DEFAULT 0,
    active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT fk_products_category FOREIGN KEY (category_id) REFERENCES categories(id),
    CONSTRAINT ck_products_price_xor CHECK ((unit_price IS NOT NULL) XOR (base_price IS NOT NULL))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
