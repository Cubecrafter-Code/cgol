import readline
from os import get_terminal_size, mkdir, path
from random import random as randfloat
from sys import argv
from time import sleep

import av
import cv2
import imageio
import numpy as np

FULL_PATH = path.dirname(path.abspath(__file__))


class Square:
    col = False

    def __init__(self, x, y, pixel_value):
        self.x = x
        self.y = y
        if Square.col:
            self.on = int(pixel_value.sum(dtype=int)) >= 300
            self.col = f"{pixel_value[2]};{pixel_value[1]};{pixel_value[0]}"
            self.pixel_value = pixel_value[::-1]
        else:
            self.on = pixel_value > 0

    def calc(self):
        count = 0
        for x in range(-1, 2):
            for y in range(-1, 2):
                if x == y == 0:
                    continue
                count += grid[(self.x + x) % width][(self.y + y) % height].on

        if self.on:
            if not (2 <= count <= 3):
                return True
        else:
            if count == 3:
                return True
        return False

    def __str__(self):

        if Square.col:
            return (
                # "\033[48;2;255;255;255m \033[0m"
                f"\033[48;2;{self.col}m \033[0m"
                if self.on
                else f"\033[38;2;{self.col}m#\033[0m"
            )
        return "X" if self.on else " "


def valid_input(prompt, return_type):
    while True:
        usr_input = input(prompt)
        try:
            return_type(usr_input)
        except ValueError:
            continue
        else:
            return return_type(usr_input)


class Simulation:
    class Load:
        class Image:
            def resize(img):
                scale = min(height / img.shape[0], width / img.shape[1])
                return cv2.resize(
                    img,
                    (
                        round(img.shape[1] * scale) - 1,
                        round(img.shape[0] * scale) - 1,
                    ),
                )

            def get_img(file_path, color=True, frame_list=None):
                Square.col = color
                return cv2.imread(
                    path.join(FULL_PATH, "saves", file_path), 1 if color else 0
                )

            async def create_collum():
                pass

            def create_grid(img):
                # resize = img.shape[0] > height or img.shape[1] > width
                global width
                global height
                height, width = img.shape[:2]

                return [
                    [Square(x, y, img[y][x]) for y in range(height)]
                    for x in range(width)
                ]

        class Text:
            def equalize_line_len(raw_lines, char_width):
                strip_lines = [line.rstrip() for line in raw_lines]
                max_line_len = max(map(len, strip_lines))
                return [format(line, f"<{max_line_len}") for line in strip_lines]

            def get_char_img(char, char_width, char_height):
                ascii_chars = cv2.imread(path.join(FULL_PATH, "font", "ascii.png"), 0)
                char_code = ord(char)
                if not (31 < char_code < 128):
                    char_code = 127
                ascii_x = char_code // 32 - 1
                ascii_y = char_code % 32
                return ascii_chars[
                    ascii_y * char_height : (ascii_y + 1) * char_height,
                    ascii_x * char_width : (ascii_x + 1) * char_width,
                ]

            def append_img_down(char_img, main_img):
                for i in range(len(char_img)):
                    main_img.append(char_img[i])

            def append_img_right(char_img, main_img):
                for i in range(len(char_img)):
                    main_img[i - len(char_img)] = np.array(
                        [*main_img[i - len(char_img)], *char_img[i]]
                    )

            def create_img_from_str_list(lines, char_width, char_height):
                global width
                global height
                width = len(lines[0]) * char_width
                height = len(lines) * char_height
                img = []
                for line in lines:
                    first_char = True
                    for char in line:
                        char_img = Simulation.Load.Text.get_char_img(
                            char, char_width, char_height
                        )
                        if first_char:
                            Simulation.Load.Text.append_img_down(char_img, img)
                        else:
                            Simulation.Load.Text.append_img_right(char_img, img)
                        first_char = False

                return np.array(img)

            def to_img(file_path):
                # file_path = path.join(FULL_PATH, "cgol_input.txt")
                with open(path.join(FULL_PATH, file_path), "r") as file:
                    raw_lines = file.readlines()
                char_width = char_height = 16
                eq_lines = Simulation.Load.Text.equalize_line_len(raw_lines, char_width)
                return Simulation.Load.Text.create_img_from_str_list(
                    eq_lines, char_width, char_height
                )

        def create_random_grid():
            chance = valid_input("Enter a percentage that should be covered: ", float)
            return [
                [
                    Square(
                        x,
                        y,
                        randfloat() < chance,
                    )
                    for y in range(height)
                ]
                for x in range(width)
            ]

        def init_grid(start_img, start_text, frame_list):
            global grid
            if start_img:
                file_path = input("Enter the path of the image: ")
                img = Simulation.Load.Image.get_img(file_path)
                frame_list.append(img[::, ::, ::-1])
                grid = Simulation.Load.Image.create_grid(img)
            elif start_text:
                file_path = input("Enter the path of the file: ")
                img = Simulation.Load.Text.to_img(file_path)
                frame_list.append(img[::, ::, ::-1] if Square.col else img)
                grid = Simulation.Load.Image.create_grid(img)
            else:
                grid = Simulation.Load.create_random_grid()

    class Display:
        def render(iteration):
            display_str = ""

            for y in range(height):
                for x in range(width):
                    display_str += str(grid[x][y])
                display_str += "\n"

            print(f"{display_str}{iteration}")

        def get_frame(alpha=False):
            img_arr = []
            if Square.col:
                for y in range(height):
                    row = []
                    for x in range(width):
                        row.append(
                            np.array(
                                (
                                    [*grid[x][y].pixel_value[::-1], 255]
                                    if alpha
                                    else [255, 255, 255]
                                )
                                if grid[x][y].on
                                else (
                                    [*grid[x][y].pixel_value[::-1], 100]
                                    if alpha
                                    else [col // 2 for col in grid[x][y].pixel_value]
                                )
                            )
                        )
                    row = np.array(row)
                    img_arr.append(row)
                return np.array(img_arr).astype("uint8")
            for y in range(height):
                row = []
                for x in range(width):
                    row.append(np.uint8(255 if grid[x][y].on else 0))
                row = np.array(row)
                img_arr.append(row)

            return np.array(img_arr)

    class Controller:
        def step():
            state_change = []
            for x in range(width):
                for y in range(height):
                    if grid[x][y].calc():
                        state_change.append(grid[x][y])
            for square in state_change:
                square.on = not square.on

        def check_seen(current_frame, frame_list):
            for frame in frame_list:
                for y in range(height):
                    if not np.all(frame[y] == current_frame[y]):
                        break
                if y == height - 1:
                    return True
            return False

        def simulate(
            usr_frame_memory, manual_step, output_gif, output_vid, output_images=None
        ):
            iteration = 0

            if usr_frame_memory:
                frame_list_len = valid_input("Enter the length of saved frames: ", int)

            else:
                frame_list_len = 2

            frame_list = []
            if not manual_step:
                Simulation.Display.render(-1)
                input()

            while True:
                Simulation.Display.render(iteration)
                if manual_step:
                    if (
                        input('Enter "Save" to save the current state: ').lower()
                        == "save"
                    ):
                        Save.image()
                else:
                    sleep(0.01)

                current_frame = Simulation.Display.get_frame()

                if output_gif or output_vid:
                    output_images.append(current_frame)

                if len(frame_list) == frame_list_len:
                    if Simulation.Controller.check_seen(current_frame, frame_list):
                        if output_gif:
                            Save.gif(output_images)
                        if output_vid:
                            Save.mp4(output_images)
                        break
                    else:
                        frame_list[iteration % frame_list_len] = current_frame
                else:
                    frame_list.append(current_frame)
                Simulation.Controller.step()
                iteration += 1
                print("\033[1F\033[2K")


class Save:
    def mkdir_saves_if_not_there_yet():
        if not (path.exists(path.join(FULL_PATH, "saves"))):
            mkdir(path.join(FULL_PATH, "saves"))

    def image():
        name = input("Enter a name for the construction: ")
        Save.mkdir_saves_if_not_there_yet()
        img = Simulation.Display.get_frame(True)
        cv2.imwrite(
            path.join(
                FULL_PATH,
                "saves",
                f"{name}.png",
            ),
            img,
        )

    def mp4(frame_list):
        name = input("Enter a name for the mp4: ")
        Save.mkdir_saves_if_not_there_yet()

        fps = 60

        container = av.open(path.join(FULL_PATH, "saves", f"{name}.mp4"), mode="w")

        stream = container.add_stream("h264", rate=fps)
        stream.height = np.array(frame_list).shape[1] * 2
        stream.width = np.array(frame_list).shape[2] * 2
        print(f"{stream.height=}\n{stream.width=}")
        stream.pix_fmt = "yuv420p"

        stream.options = {
            "crf": "10",
            "preset": "veryslow",
            "tune": "animation",
            "profile": "high",
        }

        for frame_i in range(len(frame_list)):
            img = cv2.resize(
                frame_list[frame_i],
                (stream.width, stream.height),
                interpolation=cv2.INTER_NEAREST,
            )

            frame = av.VideoFrame.from_ndarray(img, format="rgb24")
            for _ in range(fps if frame_i in [0, 1, len(frame_list) - 1] else 1):
                for packet in stream.encode(frame):
                    container.mux(packet)

        for packet in stream.encode():
            container.mux(packet)

        container.close()

    def gif(gif_frame_list):
        name = input("Enter a name for the gif: ")
        Save.mkdir_saves_if_not_there_yet()
        imageio.mimsave(
            path.join(FULL_PATH, "saves", f"{name}.gif"),
            np.array(gif_frame_list),
            duration=[1000, 2000, *[1 for _ in range(len(gif_frame_list))], 5000],
        )


def get_terminal_dimensions():
    dimensions = get_terminal_size()
    return (dimensions.columns, dimensions.lines)


def main():
    global width
    global height
    width, height = get_terminal_dimensions()
    height -= 2

    # command line arguments
    start_img = argv.__contains__("--start=img")
    start_text = argv.__contains__("--start=txt")

    manual_step = not argv.__contains__("--auto_step")
    usr_frame_memory = argv.__contains__("--custom_memory")

    output_gif = argv.__contains__("--output=gif")
    output_vid = argv.__contains__("--output=vid")

    # start Sim
    frame_list = []
    Simulation.Load.init_grid(start_img, start_text, frame_list)
    Simulation.Controller.simulate(
        usr_frame_memory, manual_step, output_gif, output_vid, frame_list
    )


if __name__ == "__main__":
    main()
