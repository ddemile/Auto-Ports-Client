from ssh import BatoceraClient
from prompt_toolkit import prompt, HTML, print_formatted_text
from html import escape
import os
from json import loads, dumps
from zipfile import ZipFile
from typer import Typer, Context, Option
from typing import Annotated

def ask(label: str, default: str = "") -> str:
    message = HTML(
        f'<style fg="#A78BFA"><b>?</b></style> '
        f'<style fg="#E5E7EB"><b>{escape(label)}</b></style> '
    )

    placeholder = HTML(
        f'<style fg="#6B7280">{escape(default)}</style>'
    ) if default else None

    value = prompt(
        message,
        placeholder=placeholder
    )

    return value.strip() or default

def confirm(label: str):
    user_input = ""

    while not user_input in ["y", "yes", "n", "no"]:
        user_input = ask(f"{label} [y/n]").lower()

    confirmed = False

    if user_input == "y" or user_input == "yes":
        confirmed = True

    return confirmed

def print_error(message: str):
    message = HTML(
        f'<style fg="#F52F57"><b>X</b></style> '
        f'<style fg="#E5E7EB"><b>{message}</b></style>'
    )
    print_formatted_text(message)

config = {}

app = Typer()

@app.command()
def main(
    ctx: Context,
    id: Annotated[str, Option(help="Project identifier.")] = "",
    title: Annotated[str, Option(help="Title of project.")] = "",
    logo_path: Annotated[str, Option(help="Path of the logo file.", )] = "",
    entry_point: Annotated[str, Option(help="Path of the main Python file.", )] = "",
    hostname: Annotated[str, Option(help="Hostname of the machine to automatically upload the bundle to.")] = "",
    no_prompt: Annotated[bool, Option("--no-prompt", help="Disables user prompts.")] = False
):
    global config
    
    if ctx.invoked_subcommand is None:
        if os.path.exists("batocera.json"):
            with open("batocera.json") as file:
                try:
                    contents = file.read()
                    config = loads(contents)
                except:
                    pass
        elif not no_prompt and not confirm("Initialize project ?"):
            exit()

        if not no_prompt:
            while not id:
                id = ask("Project id", default=config.get("id"))
        elif not id:
            id = config.get("id")
            if not id:
                print_error("Project identifier not found")
                exit()

        if not no_prompt:
            while not title:
                title = ask("Project title", default=config.get("title"))
        elif not title:
            title = config.get("title")
            if not title:
                print_error("Project title not found")
                exit()

        if not no_prompt:
            while not os.path.exists(entry_point or ""):
                if entry_point != "":
                    message = HTML(f'<style fg="#E5E7EB"><b>Entry point not found: {escape(entry_point)}</b></style>')
                    print_formatted_text(message)

                entry_point = ask("Entry point", default=config.get("entryPoint"))
        else:
            config_entry_point = config.get("entryPoint")
            if not entry_point:
                entry_point = config_entry_point
            if not os.path.exists(entry_point or ""):
                print_error("Project entry point not found")
                exit()

        if not no_prompt:
            while not os.path.exists(logo_path or ""):
                if logo_path != "":
                    message = HTML(f'<style fg="#E5E7EB"><b>Logo not found: {escape(logo_path)}</b></style>')
                    print_formatted_text(message)

                logo_path = ask("Logo path", default=config.get("logoPath"))
        else:
            config_logo_path = config.get("logoPath")
            if not logo_path:
                logo_path = config_logo_path
            if not os.path.exists(logo_path or ""):
                print_error("Project logo not found")
                exit()

        with open("batocera.json", "w+") as file:
            config["id"] = id
            config["title"] = title
            config["logoPath"] = logo_path
            config["entryPoint"] = entry_point
            file.write(dumps(config))

        message = HTML(
            f'<style fg="#A78BFA"><b>✔️</b></style>  '
            f'<style fg="#E5E7EB"><b>Saved config to batocera.json</b></style> '
        )
        print_formatted_text(message)

        bundle_name = f"{id}.zip"

        with ZipFile(bundle_name, "w") as zip:
            stack = os.listdir(".")

            try:
                stack.remove(".venv")
            except:
                pass

            try:
                stack.remove(bundle_name)
            except:
                pass

            while len(stack) > 0:
                file = stack.pop()

                zip.write(file)

                if os.path.isdir(file):
                    for inner_file in os.listdir(file):
                        stack.append(os.path.join(file, inner_file))

        message = HTML(
            f'<style fg="#A78BFA"><b>✔️</b></style>  '
            f'<style fg="#E5E7EB"><b>Created bundle at {id}.zip</b></style> '
        )
        print_formatted_text(message)

        if not hostname and not no_prompt:
            hostname = ask("Hostname (blank to skip automatic upload)")

        if not hostname:
            exit()

        try:
            client = BatoceraClient(hostname)

            client.upload(bundle_name, f"/userdata/roms/ports/bundles/{bundle_name}")
            client.execute("cd /userdata/roms/ports/Auto-Ports && . .venv/bin/activate && python src/main.py")
            client.refresh_game_list()

            message = HTML(
                f'<style fg="#A78BFA"><b>✔️</b></style>  '
                f'<style fg="#E5E7EB"><b>Uploaded bundle to {hostname}</b></style> '
            )
            print_formatted_text(message)
        except Exception as e:
            message = HTML(
                f'<style fg="#F52F57"><b>X</b></style> '
                f'<style fg="#E5E7EB"><b>Failed to upload file</b></style> '
            )
            print_formatted_text(message)
            print(e)

if __name__ == "__main__":
    app()