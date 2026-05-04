-- depends: 0007_expand_categories_icon

ALTER TABLE pizza_sizes
    ADD COLUMN allow_half TINYINT(1) NOT NULL DEFAULT 1 AFTER multiplier;

CREATE TABLE pizza_edges (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    slug VARCHAR(40) NOT NULL,
    name VARCHAR(60) NOT NULL,
    extra_price DECIMAL(8,2) NOT NULL DEFAULT 0,
    sort_order INT NOT NULL DEFAULT 0,
    active TINYINT(1) NOT NULL DEFAULT 1,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT uk_pizza_edges_slug UNIQUE (slug)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE product_size_edges (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    product_id BIGINT UNSIGNED NOT NULL,
    pizza_size_id BIGINT UNSIGNED NOT NULL,
    pizza_edge_id BIGINT UNSIGNED NOT NULL,
    CONSTRAINT uk_pse_combo UNIQUE (product_id, pizza_size_id, pizza_edge_id),
    CONSTRAINT fk_pse_product FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE,
    CONSTRAINT fk_pse_size FOREIGN KEY (pizza_size_id) REFERENCES pizza_sizes(id) ON DELETE CASCADE,
    CONSTRAINT fk_pse_edge FOREIGN KEY (pizza_edge_id) REFERENCES pizza_edges(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

ALTER TABLE order_items
    ADD COLUMN edge_id BIGINT UNSIGNED NULL AFTER half_product_name,
    ADD COLUMN edge_name VARCHAR(60) NULL AFTER edge_id,
    ADD COLUMN edge_extra_price DECIMAL(8,2) NULL AFTER edge_name,
    ADD CONSTRAINT fk_order_items_edge FOREIGN KEY (edge_id) REFERENCES pizza_edges(id) ON DELETE SET NULL;
