"""Post a small WebRTC offer to Geyser and to the LAN proxy."""

import urllib.request

OFFER = """v=0\r
o=- 0 0 IN IP4 127.0.0.1\r
s=-\r
t=0 0\r
a=group:BUNDLE 0\r
a=ice-ufrag:testufrag\r
a=ice-pwd:testpasswordtestpassword\r
m=application 9 UDP/DTLS/SCTP webrtc-datachannel\r
c=IN IP4 192.168.0.227\r
a=candidate:1 1 udp 2122260223 192.168.0.227 50000 typ host\r
a=setup:actpass\r
a=mid:0\r
a=sctp-port:5000\r
"""


def post(url: str) -> None:
	"""Print the status and body from one signaling endpoint."""
	request = urllib.request.Request(url, data=OFFER.encode("utf-8"), method="POST")
	request.add_header("Content-Type", "application/sdp")
	try:
		with urllib.request.urlopen(request, timeout=8) as response:
			body = response.read().decode("utf-8", "replace")
			print("URL", url, "status", response.status)
			print(body[:2000])
	except Exception as error:
		print("URL", url, "FAIL", error)
		if hasattr(error, "read"):
			print(error.read().decode("utf-8", "replace")[:2000])


if __name__ == "__main__":
	post("http://127.0.0.1:19132/v1/join/424242")
	post("http://127.0.0.1:19140/v1/join/424242")
