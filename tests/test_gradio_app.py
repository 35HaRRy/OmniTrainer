"""
Tests for Gradio chat interface.

These tests verify that students correctly implement the Gradio UI components
and integrate the chat functionality properly. Tests run without launching
the UI server by inspecting the component tree and mocking dependencies.
"""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
import gradio as gr

from multimodal_moderation.gradio_app import create_chat_interface, ChatSessionWithTracing


def test_create_chat_interface_returns_blocks():
    """Verify that create_chat_interface returns a Gradio Blocks object"""
    demo = create_chat_interface()

    assert isinstance(demo, gr.Blocks), \
        f"create_chat_interface should return gr.Blocks, got {type(demo)}"


def test_chatbot_uses_messages_type():
    """Verify that Chatbot is configured to use 'messages' type"""
    demo = create_chat_interface()

    chatbot = None
    for block in demo.blocks.values():
        if isinstance(block, gr.Chatbot):
            chatbot = block
            break

    assert chatbot is not None, "Chatbot component not found"
    assert chatbot.type == "messages", \
        "Chatbot should use type='messages' for multimodal support"


def test_chatbot_has_copy_button():
    """Verify that Chatbot has copy button enabled"""
    demo = create_chat_interface()

    chatbot = None
    for block in demo.blocks.values():
        if isinstance(block, gr.Chatbot):
            chatbot = block
            break

    assert chatbot is not None, "Chatbot component not found"
    assert chatbot.show_copy_button == True, \
        "Chatbot should have show_copy_button=True"


def test_demo_has_chatbot_component():
    """Verify that the demo contains a Chatbot component"""
    demo = create_chat_interface()

    chatbots = [
        block for block in demo.blocks.values()
        if isinstance(block, gr.Chatbot)
    ]

    assert len(chatbots) > 0, \
        "Demo should contain at least one gr.Chatbot component"


def test_demo_has_multimodal_textbox():
    """Verify that the demo uses MultimodalTextbox for input"""
    demo = create_chat_interface()

    textboxes = [
        block for block in demo.blocks.values()
        if isinstance(block, gr.MultimodalTextbox)
    ]

    assert len(textboxes) > 0, \
        "Demo should contain a gr.MultimodalTextbox for file uploads"


def test_multimodal_textbox_accepts_multiple_files():
    """Verify that MultimodalTextbox is configured to accept multiple files"""
    demo = create_chat_interface()

    textbox = None
    for block in demo.blocks.values():
        if isinstance(block, gr.MultimodalTextbox):
            textbox = block
            break

    assert textbox is not None, "MultimodalTextbox component not found"
    assert textbox.file_count == "multiple", \
        "MultimodalTextbox should allow multiple files (file_count='multiple')"


def test_multimodal_textbox_accepts_correct_file_types():
    """Verify that MultimodalTextbox accepts image, video, and audio files"""
    demo = create_chat_interface()

    textbox = None
    for block in demo.blocks.values():
        if isinstance(block, gr.MultimodalTextbox):
            textbox = block
            break

    assert textbox is not None, "MultimodalTextbox component not found"

    expected_types = ["image", "video", "audio"]
    for file_type in expected_types:
        assert file_type in textbox.file_types, \
            f"MultimodalTextbox should accept '{file_type}' files"


async def test_chat_with_gemini_calls_moderation():
    """Verify that chat_with_gemini integrates with moderation service"""
    # Mock the moderation API
    with patch('multimodal_moderation.gradio_app.check_content_safety') as mock_moderation:
        # Mock successful moderation
        mock_moderation.return_value = (True, "Content passed moderation", "text/plain")

        # Mock the agent run
        with patch('multimodal_moderation.gradio_app.customer_agent.run') as mock_agent:
            mock_result = MagicMock()
            mock_result.output = "AI response"
            mock_result.all_messages.return_value = []
            mock_agent.return_value = mock_result

            message = {"text": "Hello"}
            history = []
            past_messages = []

            chat_session = ChatSessionWithTracing()
            result, messages, feedback = await chat_session.chat_with_gemini(message, history, past_messages)

            # Verify moderation was called
            assert mock_moderation.called, \
                "chat_with_gemini should call check_content_safety"

            # Verify it was called with correct arguments
            mock_moderation.assert_called_with(text="Hello")


async def test_chat_with_gemini_blocks_flagged_content():
    """Verify that flagged content is blocked and not sent to AI"""
    with patch('multimodal_moderation.gradio_app.check_content_safety') as mock_moderation:
        # Mock failed moderation
        mock_moderation.return_value = (False, "Content flagged: unfriendly", "text/plain")

        with patch('multimodal_moderation.gradio_app.customer_agent.run') as mock_agent:
            message = {"text": "Inappropriate message"}
            history = []
            past_messages = []

            chat_session = ChatSessionWithTracing()
            result, messages, feedback = await chat_session.chat_with_gemini(message, history, past_messages)

            # Verify agent was NOT called (content blocked)
            assert not mock_agent.called, \
                "Agent should not be called when content is flagged"

            # Verify feedback contains warning
            assert "flagged" in feedback.lower(), \
                "Feedback should indicate content was flagged"


def _get_fn(demo, name):
    return next(f.fn for f in demo.fns.values() if f.name == name)


def test_moderation_step_runs_only_after_placeholder_succeeds():
    """The moderation step must not run when the submit step raises"""
    demo = create_chat_interface()
    deps = {dep["api_name"]: dep for dep in demo.config["dependencies"]}
    assert deps["moderate_and_respond"]["trigger_only_on_success"]


async def test_empty_submit_is_skipped_without_moderation():
    """Empty submissions should not reach moderation or start a conversation"""
    demo = create_chat_interface()
    show_placeholder = _get_fn(demo, "show_moderation_placeholder")
    moderate_and_respond = _get_fn(demo, "moderate_and_respond")

    _, _, pending = show_placeholder({"text": "", "files": []}, [])
    assert pending is None

    with patch('multimodal_moderation.gradio_app.check_content_safety') as mock_moderation:
        result = await moderate_and_respond(pending, [], [], None)

    assert not mock_moderation.called
    assert result[-1] is None, "No conversation should be started for an empty submit"


async def test_each_browser_session_gets_its_own_conversation():
    """Sessions are created per browser state and restart after End Conversation"""
    demo = create_chat_interface()
    moderate_and_respond = _get_fn(demo, "moderate_and_respond")
    end_conversation = _get_fn(demo, "end_conversation")

    with patch.object(ChatSessionWithTracing, "chat_with_gemini") as mock_chat:
        mock_chat.return_value = ("AI response", [], "feedback")
        pending = {"text": "Hello", "files": []}
        history = [{"role": "user", "content": "Checking message..."}]

        *_, session_a = await moderate_and_respond(pending, history, [], None)
        *_, session_b = await moderate_and_respond(pending, history, [], None)
        assert session_a.session_id != session_b.session_id

        *_, same_session = await moderate_and_respond(pending, history, [], session_a)
        assert same_session is session_a

        _, cleared = end_conversation(session_a)
        assert cleared is None
        assert session_a.conversation_span is None

        *_, new_session = await moderate_and_respond(pending, history, [], cleared)
        assert new_session.session_id != session_a.session_id
