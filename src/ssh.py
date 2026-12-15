from paramiko import SSHClient, RejectPolicy

class BatoceraClient:
    def __init__(self, hostname: str):
        self.hostname = hostname
        self.port = 22
        self.username = "root"
        self.password = "linux"

        self.ssh = SSHClient()
        self.ssh.load_system_host_keys()
        self.ssh.set_missing_host_key_policy(
            RejectPolicy()
        )

        self.ssh.connect(self.hostname, self.port, self.username, self.password)

        self.sftp = self.ssh.open_sftp()

    def execute(self, command: str):
        stdin, stdout, stderr = self.ssh.exec_command(command)

        exit_code = stdout.channel.recv_exit_status()

        return {
            "exit_code": exit_code,
            "stdout": stdout.read().decode(),
            "stderr": stderr.read().decode()
        }

    def refresh_game_list(self):
        return self.execute("batocera-es-swissknife --restart")

    def upload(self, local_path: str, remote_path: str):
        self.sftp.put(local_path, remote_path)