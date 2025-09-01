import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
import base64
from dotenv import load_dotenv

class CryptoUtils:
    def __init__(self):
        # 加载.env文件
        load_dotenv()
        
        key = os.getenv('AES_256_KEY')
        if not key:
            # 如果.env文件也没有，生成随机密钥
            key = AESGCM.generate_key(bit_length=256)
            print("警告: 未设置AES_256_KEY环境变量，已生成随机密钥")
        else:
            key = key.encode('utf-8')[:32].ljust(32, b'0')
        
        self.aesgcm = AESGCM(key)
    
    def encrypt(self, plaintext: str) -> str:
        """
        使用AES-256-GCM加密字符串
        
        Args:
            plaintext: 要加密的明文字符串
            
        Returns:
            base64编码的加密字符串（包含nonce和tag）
        """
        if not plaintext:
            return ""
            
        # 生成12字节的随机nonce
        nonce = os.urandom(12)
        
        # 加密数据
        plaintext_bytes = plaintext.encode('utf-8')
        ciphertext = self.aesgcm.encrypt(nonce, plaintext_bytes, None)
        
        # 组合nonce和ciphertext（ciphertext已经包含tag）
        encrypted_data = nonce + ciphertext
        
        # 返回base64编码的字符串
        return base64.b64encode(encrypted_data).decode('utf-8')
    
    def decrypt(self, encrypted_data: str) -> str:
        """
        使用AES-256-GCM解密字符串
        
        Args:
            encrypted_data: base64编码的加密字符串
            
        Returns:
            解密后的明文字符串
        """
        if not encrypted_data:
            return ""
            
        try:
            # 解码base64
            encrypted_bytes = base64.b64decode(encrypted_data.encode('utf-8'))
            
            # 分离nonce和ciphertext
            nonce = encrypted_bytes[:12]
            ciphertext = encrypted_bytes[12:]
            
            # 解密数据
            plaintext_bytes = self.aesgcm.decrypt(nonce, ciphertext, None)
            
            return plaintext_bytes.decode('utf-8')
            
        except Exception as e:
            raise ValueError(f"解密失败: {str(e)}")

# 测试代码
if __name__ == "__main__":
    crypto = CryptoUtils()
    
    # 测试加密解密
    test_text = "Hello World 测试文本"
    encrypted = crypto.encrypt(test_text)
    decrypted = crypto.decrypt(encrypted)
    
    print(f"原文: {test_text}")
    print(f"加密: {encrypted}")
    print(f"解密: {decrypted}")
    print(f"验证: {'成功' if test_text == decrypted else '失败'}")