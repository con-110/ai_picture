from crypto_utils import CryptoUtils
crypto = CryptoUtils()

encrypted_api_key = crypto.encrypt("xrkcona515")
print(encrypted_api_key)
decrypted_api_key = crypto.decrypt(encrypted_api_key)
print(decrypted_api_key)