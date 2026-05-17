-- depends: 0009_delivery_zones
ALTER TABLE customers
    ADD COLUMN cep VARCHAR(8) NULL AFTER phone,
    ADD COLUMN street VARCHAR(150) NULL AFTER cep,
    ADD COLUMN number VARCHAR(10) NULL AFTER street,
    ADD COLUMN complement VARCHAR(80) NULL AFTER number,
    ADD COLUMN neighborhood VARCHAR(100) NULL AFTER complement,
    ADD COLUMN city VARCHAR(80) NULL AFTER neighborhood,
    ADD COLUMN state CHAR(2) NULL AFTER city;

ALTER TABLE orders
    ADD COLUMN cep VARCHAR(8) NULL AFTER delivery_fee,
    ADD COLUMN street VARCHAR(150) NULL AFTER cep,
    ADD COLUMN number VARCHAR(10) NULL AFTER street,
    ADD COLUMN complement VARCHAR(80) NULL AFTER number,
    ADD COLUMN neighborhood VARCHAR(100) NULL AFTER complement,
    ADD COLUMN city VARCHAR(80) NULL AFTER neighborhood,
    ADD COLUMN state CHAR(2) NULL AFTER city;
