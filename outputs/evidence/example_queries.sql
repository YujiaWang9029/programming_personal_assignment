-- Run the examples on a copy of the submitted SQLite database.

-- 1. Retrieve one basket and show the stored quantities.
SELECT b.member_number, b.basket_date, i.item_name, bi.quantity
FROM baskets AS b
JOIN basket_items AS bi ON bi.basket_id = b.basket_id
JOIN items AS i ON i.item_id = bi.item_id
WHERE b.member_number = '1808' AND b.basket_date = '2015-07-21'
ORDER BY i.item_name;

-- 2. Combine member, item and date-range filters.
SELECT b.member_number, b.basket_date, i.item_name, bi.quantity
FROM baskets AS b
JOIN basket_items AS bi ON bi.basket_id = b.basket_id
JOIN items AS i ON i.item_id = bi.item_id
WHERE b.member_number = '1808'
  AND i.item_name = 'candy'
  AND b.basket_date BETWEEN '2015-07-01' AND '2015-07-31'
ORDER BY b.basket_date;

-- 3. Count baskets and units separately for one member.
SELECT b.member_number,
       COUNT(DISTINCT b.basket_id) AS basket_count,
       SUM(bi.quantity) AS units_purchased
FROM baskets AS b
JOIN basket_items AS bi ON bi.basket_id = b.basket_id
WHERE b.member_number = '1808'
GROUP BY b.member_number;

-- 4. Independently reproduce the five most common product pairs.
SELECT il.item_name AS item_one, ir.item_name AS item_two, COUNT(*) AS shared_baskets
FROM basket_items AS bl
JOIN basket_items AS br ON br.basket_id = bl.basket_id
JOIN items AS il ON il.item_id = bl.item_id
JOIN items AS ir ON ir.item_id = br.item_id
WHERE il.item_name < ir.item_name
GROUP BY il.item_id, ir.item_id
ORDER BY shared_baskets DESC, item_one, item_two
LIMIT 5;

-- 5. Update one quantity, read it back and roll it back.
SAVEPOINT update_example;

UPDATE basket_items
SET quantity = 3
WHERE basket_id = (
    SELECT basket_id FROM baskets WHERE member_number = '1808' AND basket_date = '2015-07-21'
) AND item_id = (
    SELECT item_id FROM items WHERE item_name = 'candy'
);

SELECT changes() AS updated_rows;

SELECT bi.quantity AS quantity_after_update
FROM basket_items AS bi
JOIN baskets AS b ON b.basket_id = bi.basket_id
JOIN items AS i ON i.item_id = bi.item_id
WHERE b.member_number = '1808' AND b.basket_date = '2015-07-21' AND i.item_name = 'candy';

ROLLBACK TO update_example;
RELEASE update_example;

SELECT bi.quantity AS quantity_after_rollback
FROM basket_items AS bi
JOIN baskets AS b ON b.basket_id = bi.basket_id
JOIN items AS i ON i.item_id = bi.item_id
WHERE b.member_number = '1808' AND b.basket_date = '2015-07-21' AND i.item_name = 'candy';
