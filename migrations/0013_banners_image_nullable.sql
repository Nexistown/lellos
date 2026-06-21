-- depends: 0012_banners

ALTER TABLE banners MODIFY COLUMN image_url VARCHAR(255) NULL DEFAULT NULL;
