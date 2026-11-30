import yaml
import argparse
import subprocess
import shutil
from pathlib import Path

class CVData(object):
    def __init__(self, yaml_path):
        with open(yaml_path, "r") as yaml_file:
            self.yaml_obj = yaml.safe_load(yaml_file)

    def find_section(self, title):
        for section in self.yaml_obj:
            if section["name"] == title:
                return section
        raise KeyError(f"No {title} section in cv_data")


def build_tex(command, *args):
    latex_str =  f"\\{command}"
    for arg in args:
        latex_str += f"{{{arg}}}".replace("&","\\&")
    latex_str += "\n"
    return latex_str


def date_range(role):
    return f"{role["start"]} – {"Present" if "end" not in role else role["end"]}"


def format_list(items):
    list_str = items[0]
    for item in items[1:]:
        list_str += f", {item}"
    return list_str


def load_cv_data(cv_data_path):
    if cv_data_path is None:
        cv_data_path = Path(__file__).resolve().parent.parent / "_data" / "cv.yml"
    print(f"Loading CV data from {cv_data_path}")
    return CVData(cv_data_path)


def build_sections(cv_data):
    print("Autogenerating resume sections from CV data...")
    autogen_dir = Path(__file__).resolve().parent / "autogen"

    education = cv_data.find_section("education")
    education_tex = ""
    for school in education["schools"]:
        education_tex += build_tex("placeStart", school["name"], school["location"])
        for degree in school["degrees"]:
            education_tex += build_tex("role", degree["title"], degree["byline"]+f" (GPA {degree["gpa"]})", degree["end"])
        education_tex += build_tex("placeEnd")
        education_tex += build_tex("classes", format_list(school["focuses"]))
    with open(autogen_dir / "education.tex", "w") as tex_file:
        tex_file.write(education_tex)

    experience = cv_data.find_section("experience")
    experience_tex = ""
    for place in experience["places"]:
        if place["priority"] == 1:
            experience_tex += build_tex("placeStart", place["name"], place["location"])
            experience_tex += build_tex("role", place["title"]+":", place["byline"], date_range(place))
            experience_tex += build_tex("placeEnd")
            experience_tex += "\\resumeItemListStart\n"
            for bullet in place["bullets"]:
                experience_tex += build_tex("resumeItem", bullet)
            experience_tex += "\\resumeItemListEnd\n"
    with open(autogen_dir / "experience.tex", "w") as tex_file:
        tex_file.write(experience_tex)

    projects = cv_data.find_section("projects")
    projects_tex = ""
    for project in projects["projects"]:
        if project["priority"] == 1:
            projects_tex += build_tex("project", project["name"], project["affiliation"], date_range(project))
            projects_tex += "\\resumeItemListStart\n"
            for bullet in project["bullets"]:
                projects_tex += build_tex("resumeItem", bullet.replace("&","\\&"))
            projects_tex += "\\resumeItemListEnd\n"
    with open(autogen_dir / "projects.tex", "w") as tex_file:
        tex_file.write(projects_tex)

    skills = cv_data.find_section("skills")
    skills_tex = ""
    for skillset in skills["sets"]:
        skills_tex += build_tex("skillset", skillset["name"], format_list(skillset["skills"]))
    with open(autogen_dir / "skills.tex", "w") as tex_file:
        tex_file.write(skills_tex)


def generate_pdf():
    print("Generating resume PDF")
    subprocess.run([
        "pdflatex",
        "-output-directory",
        Path(__file__).resolve().parent,
        Path(__file__).resolve().parent / "resume.tex"
    ], capture_output=True)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
                        prog='generate-resume',
                        description='Autogenerate TeX files for each section in the resume template.')
    parser.add_argument("--path", help="Path to the YAML file containing CV data")
    parser.add_argument("--copy", action='store_true', help="Copy resume to website assets folder, overwriting existing")
    args = parser.parse_args()

    cv_data = load_cv_data(args.path)

    build_sections(cv_data)

    generate_pdf()

    if args.copy:
        print("Copying to website assets folder")
        shutil.copy2(Path(__file__).resolve().parent / "resume.pdf", Path(__file__).resolve().parent.parent / "assets" / "documents" / "ResumeRonakRoy.pdf")
    