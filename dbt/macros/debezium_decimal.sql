{% macro debezium_decimal(payload_expression, field_name, scale) -%}
(
    SELECT CAST(toDecimal128(scaled_value, 0) / {{ 10 ** scale }} AS Decimal(19, {{ scale }}))
    FROM
    (
        SELECT reinterpretAsInt128(reverse(concat(
            repeat(sign_byte, 16 - length(bytes)), bytes
        ))) AS scaled_value
        FROM
        (
            SELECT
                base64Decode(JSONExtractString({{ payload_expression }}, '{{ field_name }}')) AS bytes,
                if(bitAnd(reinterpretAsUInt8(substring(bytes, 1, 1)), 128) = 0,
                   unhex('00'), unhex('FF')) AS sign_byte
        )
    )
)
{%- endmacro %}
