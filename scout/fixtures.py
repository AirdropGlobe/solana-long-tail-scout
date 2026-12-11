"""Sample market rows for the offline demo.

These rows are illustrative sample data with the exact shape of the
CoinGecko ``/coins/markets`` response. They exist so the demo and the
test suite run with no key and no network. Live mode never uses them.
"""

SAMPLE_ROWS = [
    {
        "id": "sample-dex", "symbol": "sdex", "name": "Sample DEX",
        "current_price": 0.42, "market_cap": 84_000_000,
        "fully_diluted_valuation": 126_000_000, "total_volume": 9_600_000,
        "price_change_percentage_24h_in_currency": 6.2,
        "price_change_percentage_7d_in_currency": 18.4,
        "price_change_percentage_30d_in_currency": 31.0,
        "ath_change_percentage": -78.5, "market_cap_rank": 210,
    },
    {
        "id": "sample-oracle", "symbol": "sorl", "name": "Sample Oracle",
        "current_price": 1.87, "market_cap": 240_000_000,
        "fully_diluted_valuation": 890_000_000, "total_volume": 4_100_000,
        "price_change_percentage_24h_in_currency": 1.1,
        "price_change_percentage_7d_in_currency": 4.6,
        "price_change_percentage_30d_in_currency": 9.2,
        "ath_change_percentage": -64.0, "market_cap_rank": 130,
    },
    {
        "id": "sample-meme", "symbol": "smeme", "name": "Sample Meme",
        "current_price": 0.00031, "market_cap": 18_500_000,
        "fully_diluted_valuation": 18_500_000, "total_volume": 22_000_000,
        "price_change_percentage_24h_in_currency": 84.0,
        "price_change_percentage_7d_in_currency": 140.0,
        "price_change_percentage_30d_in_currency": 60.0,
        "ath_change_percentage": -41.0, "market_cap_rank": 420,
    },
    {
        "id": "sample-depin", "symbol": "sdpn", "name": "Sample DePIN",
        "current_price": 0.095, "market_cap": 36_000_000,
        "fully_diluted_valuation": 95_000_000, "total_volume": 1_850_000,
        "price_change_percentage_24h_in_currency": -2.4,
        "price_change_percentage_7d_in_currency": 7.9,
        "price_change_percentage_30d_in_currency": 22.5,
        "ath_change_percentage": -86.2, "market_cap_rank": 330,
    },
    {
        "id": "sample-gaming", "symbol": "sgame", "name": "Sample Gaming",
        "current_price": 0.012, "market_cap": 9_800_000,
        "fully_diluted_valuation": 60_000_000, "total_volume": 310_000,
        "price_change_percentage_24h_in_currency": 0.4,
        "price_change_percentage_7d_in_currency": -3.1,
        "price_change_percentage_30d_in_currency": 5.0,
        "ath_change_percentage": -93.0, "market_cap_rank": 510,
    },
    {
        "id": "sample-stable", "symbol": "usdc", "name": "USD Coin",
        "current_price": 1.0, "market_cap": 40_000_000_000,
        "fully_diluted_valuation": 40_000_000_000, "total_volume": 5_000_000_000,
        "price_change_percentage_24h_in_currency": 0.01,
        "price_change_percentage_7d_in_currency": 0.0,
        "price_change_percentage_30d_in_currency": 0.0,
        "ath_change_percentage": -0.4, "market_cap_rank": 6,
    },
]
