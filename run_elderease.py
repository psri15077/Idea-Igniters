
import http.server
import socketserver
import webbrowser
import os
import sys

# Port to serve on
PORT = 8000

# Directory containing the web files
WEB_DIR = r"c:\Users\Umamaheswari\OneDrive\web"

def run_server():
    # Change to the web directory
    os.chdir(WEB_DIR)
    
    Handler = http.server.SimpleHTTPRequestHandler
    
    # Allow address reuse prevents 'Address already in use' errors on restart
    socketserver.TCPServer.allow_reuse_address = True
    
    with socketserver.TCPServer(("", PORT), Handler) as httpd:
        url = f"http://localhost:{PORT}"
        print(f"✅ ElderEase running at: {url}")
        print("Press Ctrl+C to stop the server.")
        
        # Open the browser automatically
        webbrowser.open(url)
        
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\n🛑 Server stopped.")
            sys.exit(0)

if __name__ == "__main__":
    run_server()
