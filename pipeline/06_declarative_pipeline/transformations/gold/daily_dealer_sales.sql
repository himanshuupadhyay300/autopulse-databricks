-- AutoPulse module 06 | gold | batch aggregate over the SDP silver table -> materialized view
-- The pipeline decides between incremental refresh and full recompute.
CREATE OR REFRESH MATERIALIZED VIEW daily_dealer_sales (
  CONSTRAINT net_amount_non_negative EXPECT (net_amount >= 0)
)
COMMENT 'Daily sales per dealer and product type (non-cancelled order lines)'
TBLPROPERTIES ('quality' = 'gold')
AS SELECT
  order_date,
  dealer_id,
  product_type,
  COUNT(DISTINCT order_id) AS orders,
  COUNT(*)                 AS order_lines,
  SUM(quantity)            AS units,
  CAST(SUM(net_price) AS DECIMAL(18, 2)) AS net_amount
FROM sales_orders
WHERE order_status <> 'CANCELLED'
GROUP BY ALL;
