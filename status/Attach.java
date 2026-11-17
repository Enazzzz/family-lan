package lan.time;

import com.sun.tools.attach.VirtualMachine;

/**
 * Loads the time agent into the running Minecraft process.
 */
public final class Attach {
	/**
	 * Attaches to a process id and loads the agent jar.
	 */
	public static void main(String[] arguments) throws Exception {
		if (arguments.length != 2) {
			throw new IllegalArgumentException("need a process id and an agent jar");
		}
		VirtualMachine machine = VirtualMachine.attach(arguments[0]);
		try {
			machine.loadAgent(arguments[1]);
		} catch (Exception exception) {
			Throwable cause = exception.getCause();
			if (cause != null) {
				cause.printStackTrace();
			}
			throw exception;
		} finally {
			machine.detach();
		}
	}
}
