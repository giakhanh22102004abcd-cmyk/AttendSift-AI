"""Run privately to generate an owner recovery code and its Vercel setting."""
import hashlib
import secrets


def main():
    code=secrets.token_hex(24)
    print('OWNER RECOVERY CODE (keep offline; never commit or share):')
    print('-'.join(code[i:i+8] for i in range(0,len(code),8)))
    print('\nSet this hash in Vercel, then deploy:')
    print('CHAMCONG_RECOVERY_CODE_SHA256='+hashlib.sha256(code.encode('ascii')).hexdigest())
    print('\nThe code can reset the administrator password once. Generate a new code after use.')


if __name__=='__main__':main()
