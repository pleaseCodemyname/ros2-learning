import rclpy
import requests
import json
import threading
import time
import subprocess
import signal
import numpy as np
from rclpy.node import Node
from rclpy.executors import ExternalShutdownException, SingleThreadedExecutor
from rclpy.action import ActionClient
from rclpy.signals import SignalHandlerOptions
from color_seeker_interfaces.action import GoToColor
from faster_whisper import WhisperModel
from color_seeker_interfaces.srv import WhereIs


class Commander(Node):
    def __init__(self):
        super().__init__('commander')
        self.cli = ActionClient(self, GoToColor, 'go_to_color')
        self.cli.wait_for_server()
        self.where_cli = self.create_client(WhereIs, 'where_is')
        self.goal_handle = None
        self.result_future = None
        self.queue = []

    # 메서드: 클래스 안의 함수
    def feedback_callback(self, feedback_msg):
        msg = feedback_msg.feedback.pixel_count
        self.get_logger().info(f'칸 수: {msg}')

    def goal_response_callback(self, future):
        self.goal_handle = future.result()
        self.result_future = self.goal_handle.get_result_async()
        self.result_future.add_done_callback(self.get_result_callback)

    def get_result_callback(self, future):
        response = future.result()
        if future is self.result_future:
            self.goal_handle = None  # goal이 끝났으니 None으로 → 진행 중인 goal 없음
            if response.result.success:
                if self.queue:
                    next_color = self.queue.pop(0)
                    self.send_color(next_color)
        self.get_logger().info(f'{response.status}, {response.result.success}')

    def send_color(self, color):
        goal = GoToColor.Goal(color=color)  # Goal 객체 만들기
        if self.goal_handle is not None:
            self.goal_handle.cancel_goal_async()
            self.get_logger().info('취소 요청')
        send_goal_future = self.cli.send_goal_async(
            goal, feedback_callback=self.feedback_callback
        )  # send_goal_async가 goal 객체를 서버로 보냄, 결과는 future, feedback_callbakc에는 클래스에 만든 메서드를 괄호 없이 넘김
        send_goal_future.add_done_callback(self.goal_response_callback)

    def ask_where(self, name):
        if not self.where_cli.wait_for_service(timeout_sec=1.0):
            self.get_logger().warn('where_is 서비스 없음 (launch가 켜져 있나?)')
            return None
        req = WhereIs.Request()
        req.name = name
        future = self.where_cli.call_async(req)
        start_time = time.perf_counter()
        while not future.done() and time.perf_counter() - start_time < 2.0:
            time.sleep(0.05)
        if future.done():
            return future.result()
        else:
            self.get_logger().warn(f'where_is 응답 없음 (2초)')
            return None


def choose_color(command):
    # 괄호 안에 문자열을 나란히 쓰면 하나로 이어 붙음(줄 사이에 쉼표 없음). 줄바꿈은 각 줄 끝의 \n
    prompt = (
        'You control a robot. Read the Korean command and decide where the robot should go.\n'
        'Places the robot can go:\n'
        '- red: the red box (빨간색, 딸기색 ...)\n'
        '- blue: the blue box (파란색, 하늘색, 바다색 ...)\n'
        '- green: the green box (초록색, 풀색, 잔디색 ...)\n'
        '- fire_extinguisher: 소화기\n'
        '- traffic_cone: 공사 콘, 고깔, 라바콘\n'
        '- office_chair: 의자\n'
        'Rules:\n'
        '- If the command names one of the objects above, answer that object, even if a color word is also there.\n'
        '- A color word without one of those objects means the box of that color.\n'
        '- If the command says NOT to go somewhere (말고, 아니라, 가지 마), leave it out of the list completely.\n'
        '- If the command means stop or wait (멈춰, 그만, 서, 기다려, 대기), answer stop.\n'
        '- Any other color (yellow, purple, ...) or other object that is not in the list (책상, 문, 사람, ...) -> unknown. Do not guess.\n'
        '- intent is where only if the command asks WHERE something is (어디, 어딨어, 위치, 봤어). The asked things are the places (visit: true).\n'
        '- 찾아 (find) means go there: intent is go. Everything that is not a question about location is intent: go, including unknown and stop.\n'
        '- If the command is neither about going somewhere nor asking where something is, answer unknown.\n'
        'Usually the answer has one item. Use more items only when the command asks to visit several places in order.\n'
        'For each place the command mentions, write the Korean words for it (words), which target it is (target), and whether the robot should go there (visit: false if the command says not to go). '
        'A color word together with an object (빨간 고깔) is ONE place: the object.\n'
        'Examples:\n'
        '빨간 컵으로 가 -> [{words: 빨간 컵, target: red, visit: true}]\n'
        '노란 거 -> [{words: 노란 거, target: unknown, visit: true}]\n'
        '파란 거 말고 초록 상자로 -> [{words: 파란 거, target: blue, visit: false}, {words: 초록 상자, target: green, visit: true}]\n'
        '그만 -> [{words: 그만, target: stop, visit: true}]\n'
        '빨간거 갔다가 초록으로 -> [{words: 빨간거, target: red, visit: true}, {words: 초록, target: green, visit: true}]\n'
        '주황 고깔 갔다가 파란 상자 -> [{words: 주황 고깔, target: traffic_cone, visit: true}, {words: 파란 상자, target: blue, visit: true}]\n'
        '책상으로 가 -> [{words: 책상, target: unknown, visit: true}]\n'
        '빨간 상자 어딨어? -> intent: where, [{words: 빨간 상자, target: red, visit: true}]\n'
        'All other examples above have intent: go.\n'
        f'Sentence: {command}'
    )
    body = {
        'model': 'llama3.1:8b',
        'prompt': prompt,
        'stream': False,
        'options': {'temperature': 0},
        'format': {
            'type': 'object',
            'properties': {
                'intent': {'type': 'string', 'enum': ['go', 'where']},
                'places': {
                    'type': 'array',
                    'items': {
                        'type': 'object',
                        'properties': {
                            'words': {'type': 'string'},
                            'target': {
                                'type': 'string',
                                'enum': [
                                    'red',
                                    'blue',
                                    'green',
                                    'fire_extinguisher',
                                    'traffic_cone',
                                    'office_chair',
                                    'unknown',
                                    'stop',
                                ],
                            },
                            'visit': {'type': 'boolean'},
                        },
                        'required': ['words', 'target', 'visit'],
                    },
                },
            },
            'required': ['intent', 'places'],
        },
        'keep_alive': '30m',
    }
    try:
        http_response = requests.post(
            'http://localhost:11434/api/generate', json=body, timeout=30
        )  # body(딕셔너리)를 JSON(문자열)로 바꿔 Ollama에 POST로 보내고, 답이 올 때까지(최대 30초) 기다려서 HTTP 응답을 받음
        data = http_response.json()  # http_response.json()으로 그 body(json)를 딕셔너리로 바꿈
        answer_text = data[
            'response'
        ]  # data에서 response칸을 꺼냄, 그런데 아직 문자열임 '{ "color": "blue" },
        # print(f'토큰: {data["eval_count"]}, 시간: {data["eval_duration"]/1e9}, 답: {answer_text!r}')
        answer = json.loads(answer_text)
        places = answer['places']
        intent = answer['intent']
        colors = []
        for place in places:
            if place['visit']:
                colors.append(place['target'])
        if len(colors) == 0:
            colors = ['unknown']
        if intent == 'where' and 'unknown' not in colors:
            colors.insert(0, 'where')
        return colors
    except requests.exceptions.RequestException:  # RequestException은 requests 에러들의 부모클래스. 그래서 ConnectionError(꺼짐)뿐 아니라 Timeout(30초 초과)도 같이 잡힘
        return None  # None = 답이 없다고 돌려주는 값. unknown은 "LLM이 보고 모르겠다고 함"이고, None은 "LLM에 물어보지도 못함"임


# 정지는 안전 기능이라 LLM보다 먼저, 단어가 들어 있기만 하면 stop(Ollama가 꺼져 있어도 동작)
# "잠깐 멈춰봐", "잠깐 서봐"를 LLM이 blue로 읽은 적이 있음. 다른 뜻의 문장도 stop으로 잡힐 수 있지만, 멈추는 쪽으로 틀리는 게 안전함
STOP_WORDS = ['멈춰', '그만', '정지', '스톱', '서봐', '서 봐', '기다려']


def listen(model):
    proc = subprocess.Popen(
        ['parecord', '--channels=1', '--rate=16000', '/tmp/cmd.wav']
    )  # 녹음 시작: parecord를 프로그램으로 켜기 (/tmp/cmd.wav로 저장)
    input('다 말했으면 Enter')
    proc.send_signal(
        signal.SIGINT
    )  # 녹음 끝: parecord에 Ctrl + C 신호 보내기 -> 끝날 때까지 기다리기
    proc.wait()  # parecord가 파일을 다 쓰고 꺼질 때까지 기다림. 이게 없으면 파일이 덜 써진 상태로 transcribe할 수 있음
    segments, info = model.transcribe('/tmp/cmd.wav', language='ko', vad_filter=True)
    text = ''
    for i in segments:
        text += i.text
    return text.strip()


def interpret(command):
    # 문장 → ["red"]/["blue"]/["green"]/["unknown"]/["stop"], LLM에 못 물어보면 None
    # main과 tools/eval_commands.py가 같이 쓴다(테스트하는 것과 로봇이 쓰는 것이 같아야 해서)
    if any(word in command for word in STOP_WORDS):
        return ['stop']
    return choose_color(command)


def main(args=None):
    rclpy.init(args=args, signal_handler_options=SignalHandlerOptions.NO)
    commander = Commander()
    executor = SingleThreadedExecutor()
    executor.add_node(commander)
    spin_thread = threading.Thread(target=executor.spin, daemon=True)
    spin_thread.start()
    commander.get_logger().info('LLM 준비 중...')
    warmup = choose_color('빨간 거')
    if warmup is None:
        commander.get_logger().warn('LLM 연결 실패, 명령할 때 다시시도')
    else:
        commander.get_logger().info('LLM 준비 완료')
    commander.get_logger().info('STT 준비 중')
    # warmup은 transcribe를 부르되, 파일 경로 자리에 1초짜리 무음을 넣기
    model = WhisperModel('large-v3-turbo', device='cuda', compute_type='int8_float16')
    segments, info = model.transcribe(
        np.zeros(16000, dtype=np.float32), language='ko'
    )  # 0이 16000칸 = 16000Hz로 1초 = 무음 1초. Whisper는 소리를 float32 숫자로 받아서 dtype을 맞춤(OpenCV에서 uint8을 맞춘 것과 같은 이유)
    list(
        segments
    )  # segments는 꺼낼 때 계산하는데, listen에서는 for가 꺼냈는데, 웜업은 글자가 필요 없으니 list()로 한 번에 다 꺼내기만 함. 이 줄이 없으면 실제 계산을 안해서 웜업이 안됨
    commander.get_logger().info('STT 준비 완료')
    try:
        while True:
            command = input('명령 (Enter만 치면 음성): ')
            if command == '':
                command = listen(model)
            # 음성 결과가 비었으면
            if command == '':
                commander.get_logger().warn('알아들은 말 없음, 하던 일 계속')
                continue
            commander.get_logger().info(f'{command}')
            colors = interpret(command)  # 정지 단어면 LLM 없이 바로 ['stop'], 아니면 LLM
            if colors is None:
                commander.get_logger().error('LLM 연결 실패')
                continue
            commander.get_logger().info(f'{colors}')
            if 'stop' in colors:
                if commander.goal_handle is None:
                    commander.get_logger().warn('진행 중인 goal 없음')
                else:
                    commander.goal_handle.cancel_goal_async()
                    commander.get_logger().info('취소 요청')
                commander.queue = []
                continue
            if (
                'unknown' in colors
            ):  # 알아듣지 못한 말 때문에 하던 goal을 취소하지 않도록, goal을 보내지 않고 넘어감
                commander.get_logger().warn('알 수 없는 명령, 하던 일 계속')
                continue
            if colors[0] == 'where':
                for name in colors[1:]:
                    response = commander.ask_where(name)
                    if response is None:
                        commander.get_logger().error('서비스 응답 없음')
                    elif response.found:
                        commander.get_logger().info(
                            f'{name}: 지도 ({response.x:.2f}, {response.y:.2f}), {response.seconds_ago / 60:.0f}분 전에 봄'
                        )
                    else:
                        commander.get_logger().info(f'{name}: 본 적 없음')
                continue
            commander.queue = colors[1:]
            commander.send_color(colors[0])
    except (KeyboardInterrupt, ExternalShutdownException):
        pass
    finally:
        if commander.goal_handle is not None:
            cancel_future = commander.goal_handle.cancel_goal_async()
            start_time = time.perf_counter()
            while (
                not cancel_future.done() and time.perf_counter() - start_time < 1.0
            ):  # time.time() = 지금 잰 시간, start_time = while 전에 잰 시간
                time.sleep(0.05)
            if cancel_future.done():
                commander.get_logger().info('종료: goal 취소 응답 받음')
            else:
                commander.get_logger().warn('종료: 1초 동안 취소 응답 없음')
        commander.queue = []
        executor.shutdown()  # spin 루프를 멈추라고 알림
        spin_thread.join(timeout=1.0)  # 그 스레드가 실제로 끝날 때까지 최대 1초 기다림
        commander.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
