Add-Type -TypeDefinition @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class WinEnum {
	public delegate bool EnumProc(IntPtr h, IntPtr l);
	[DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc cb, IntPtr l);
	[DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
	[DllImport("user32.dll")] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
	[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
	[StructLayout(LayoutKind.Sequential)]
	public struct RECT { public int L; public int T; public int R; public int B; }
}
"@
$list = New-Object System.Collections.Generic.List[string]
[WinEnum]::EnumWindows({
	param($h, $l)
	if ([WinEnum]::IsWindowVisible($h)) {
		$sb = New-Object System.Text.StringBuilder 512
		[void][WinEnum]::GetWindowText($h, $sb, 512)
		$title = $sb.ToString()
		if ($title) {
			$rect = New-Object WinEnum+RECT
			[void][WinEnum]::GetWindowRect($h, [ref]$rect)
			$width = $rect.R - $rect.L
			$height = $rect.B - $rect.T
			if ($width -gt 200 -and $height -gt 200) {
				$list.Add("$title | x=$($rect.L) y=$($rect.T) w=$width h=$height")
			}
		}
	}
	return $true
}, [IntPtr]::Zero) | Out-Null
$list
