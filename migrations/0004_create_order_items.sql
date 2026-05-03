-- depends: 0003_create_orders
CREATE TABLE order_items (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    order_id BIGINT UNSIGNED NOT NULL,
    product_id BIGINT UNSIGNED NULL,
    product_name VARCHAR(120) NOT NULL,
    product_image_key VARCHAR(60) NULL,
    size_key VARCHAR(4) NULL,
    size_label VARCHAR(20) NULL,
    half_product_id BIGINT UNSIGNED NULL,
    half_product_name VARCHAR(120) NULL,
    unit_price DECIMAL(8,2) NOT NULL,
    qty INT UNSIGNED NOT NULL,
    subtotal DECIMAL(10,2) NOT NULL,
    CONSTRAINT fk_order_items_order FOREIGN KEY (order_id) REFERENCES orders(id) ON DELETE CASCADE,
    CONSTRAINT fk_order_items_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE SET NULL,
    CONSTRAINT fk_order_items_half_product FOREIGN KEY (half_product_id) REFERENCES products(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
