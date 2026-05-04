ALTER TABLE order_items
    DROP FOREIGN KEY fk_order_items_edge,
    DROP COLUMN edge_extra_price,
    DROP COLUMN edge_name,
    DROP COLUMN edge_id;
DROP TABLE IF EXISTS product_size_edges;
DROP TABLE IF EXISTS pizza_edges;
ALTER TABLE pizza_sizes DROP COLUMN allow_half;
