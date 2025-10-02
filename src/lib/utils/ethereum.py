CHAIN_EXPLORER_MAP = {
    1: 'https://etherscan.io',  # Ethereum Mainnet
    5: 'https://goerli.etherscan.io',  # Goerli Testnet
    11155111: 'https://sepolia.etherscan.io',  # Sepolia Testnet
    137: 'https://polygonscan.com',  # Polygon Mainnet
    80001: 'https://mumbai.polygonscan.com',  # Polygon Mumbai Testnet
    56: 'https://bscscan.com',  # BNB Smart Chain Mainnet
    97: 'https://testnet.bscscan.com',  # BNB Smart Chain Testnet
    42161: 'https://arbiscan.io',  # Arbitrum One
    421613: 'https://goerli.arbiscan.io',  # Arbitrum Goerli
    10: 'https://optimistic.etherscan.io',  # Optimism
    420: 'https://goerli-optimism.etherscan.io',  # Optimism Goerli
    43114: 'https://snowtrace.io',  # Avalanche C-Chain
    43113: 'https://testnet.snowtrace.io',  # Avalanche Fuji Testnet
    250: 'https://ftmscan.com',  # Fantom Opera
    4002: 'https://testnet.ftmscan.com',  # Fantom Testnet
    1284: 'https://moonscan.io',  # Moonbeam
    1287: 'https://moonbase.moonscan.io',  # Moonbase Alpha
    1285: 'https://moonriver.moonscan.io',  # Moonriver
    100: 'https://gnosisscan.io',  # Gnosis Chain
    42220: 'https://celoscan.io',  # Celo Mainnet
    44787: 'https://alfajores.celoscan.io',  # Celo Alfajores Testnet
    1666600000: 'https://explorer.harmony.one',  # Harmony Mainnet
    1666700000: 'https://explorer.testnet.harmony.one',  # Harmony Testnet
}

def get_explorer_address_url(chain_id, address):
    return f"{CHAIN_EXPLORER_MAP[chain_id]}/address/{address}"

def get_explorer_tx_url(chain_id, tx_hash):
    return f"{CHAIN_EXPLORER_MAP[chain_id]}/tx/{tx_hash}"

def get_explorer_block_url(chain_id, block_number):
    return f"{CHAIN_EXPLORER_MAP[chain_id]}/block/{block_number}"

def get_explorer_token_url(chain_id, token_address):
    return f"{CHAIN_EXPLORER_MAP[chain_id]}/token/{token_address}"

