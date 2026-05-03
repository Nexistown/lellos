-- depends: 0004_create_order_items
CREATE TABLE payments (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    order_id BIGINT UNSIGNED NOT NULL,
    provider VARCHAR(20) NOT NULL DEFAULT 'mercadopago',
    external_id VARCHAR(80) NULL,
    status ENUM('pending','approved','rejected','refunded','cancelled') NOT NULL,
    amount DECIMAL(10,2) NOT NULL,
    paid_at DATETIME NULL,
    raw_payload JSON NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_payments_order FOREIGN KEY (order_id) REFERENCES orders(id),
    CONSTRAINT uk_payments_external UNIQUE (provider, external_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
