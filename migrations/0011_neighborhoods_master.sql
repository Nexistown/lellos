-- depends: 0010_address_fields
CREATE TABLE neighborhoods (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    city VARCHAR(100) NOT NULL,
    uf CHAR(2) NOT NULL,
    CONSTRAINT uk_neighborhood UNIQUE (name, city, uf)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
