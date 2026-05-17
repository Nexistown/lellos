ALTER TABLE orders
    DROP COLUMN state,
    DROP COLUMN city,
    DROP COLUMN neighborhood,
    DROP COLUMN complement,
    DROP COLUMN number,
    DROP COLUMN street,
    DROP COLUMN cep;

ALTER TABLE customers
    DROP COLUMN state,
    DROP COLUMN city,
    DROP COLUMN neighborhood,
    DROP COLUMN complement,
    DROP COLUMN number,
    DROP COLUMN street,
    DROP COLUMN cep;
