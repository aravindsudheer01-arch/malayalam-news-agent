from unittest.mock import Mock
import pytest
import digest.providers as providers
import digest.translate_summarize as processing

@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    monkeypatch.setenv("LLM_MIN_INTERVAL_SECONDS", "0")
    for key in ('LLM_PROVIDER','LLM_MODEL','GROQ_API_KEY','OPENAI_API_KEY','GEMINI_API_KEY','TRANSLATION_PROVIDER','TRANSLATION_MODEL','SUMMARY_PROVIDER','SUMMARY_MODEL'):
        monkeypatch.delenv(key, raising=False)


def test_groq_default(monkeypatch):
    monkeypatch.setenv('GROQ_API_KEY','fake')
    factory=Mock()
    monkeypatch.setattr(providers,'OpenAI',factory)
    _,model=providers.create_client()
    assert model=='openai/gpt-oss-20b'
    assert factory.call_args.kwargs['base_url']=='https://api.groq.com/openai/v1'


def test_openai_switch(monkeypatch):
    monkeypatch.setenv('LLM_PROVIDER','openai')
    monkeypatch.setenv('OPENAI_API_KEY','fake')
    monkeypatch.setattr(providers,'OpenAI',Mock())
    _,model=providers.create_client()
    assert model=='gpt-4o-mini'


def test_missing_key_does_not_fall_back(monkeypatch):
    monkeypatch.setenv('OPENAI_API_KEY','fake')
    with pytest.raises(ValueError,match='GROQ_API_KEY'): providers.create_client()


def test_chat_api(monkeypatch):
    client=Mock()
    client.chat.completions.create.return_value=Mock(choices=[Mock(finish_reason='stop',message=Mock(content=' English news '))])
    monkeypatch.setattr(providers,'create_client',lambda task=None:(client,'model'))
    assert providers.generate_text('Translate','വാർത്ത')=='English news'
    assert client.chat.completions.create.call_args.kwargs['messages'][1]['content']=='വാർത്ത'
    client.responses.create.assert_not_called()


@pytest.mark.parametrize('function,args',[(processing.translate_title,(' ',)),(processing.translate_ml_to_en,('',)),(processing.summarize_en,('Title',' '))])
def test_blank_input_skips_provider(monkeypatch,function,args):
    generate=Mock()
    monkeypatch.setattr(processing,'generate_text',generate)
    assert function(*args)==''
    generate.assert_not_called()


def test_incomplete_output_rejected(monkeypatch):
    client=Mock()
    client.chat.completions.create.return_value=Mock(choices=[Mock(finish_reason='length',message=Mock(content='truncated'))])
    monkeypatch.setattr(providers,'create_client',lambda task=None:(client,'model'))
    with pytest.raises(RuntimeError,match='complete'): providers.generate_text('Translate','text')


def test_split_providers_ignore_legacy_model(monkeypatch):
    monkeypatch.setenv('LLM_MODEL', 'legacy-model')
    monkeypatch.setenv('TRANSLATION_PROVIDER', 'gemini')
    monkeypatch.setenv('SUMMARY_PROVIDER', 'groq')
    monkeypatch.setenv('GEMINI_API_KEY', 'fake-google')
    monkeypatch.setenv('GROQ_API_KEY', 'fake-groq')
    factory = Mock()
    monkeypatch.setattr(providers, 'OpenAI', factory)
    _, model = providers.create_client('translation')
    assert model == 'gemini-3.5-flash-lite'
    assert factory.call_args.kwargs['api_key'] == 'fake-google'
    assert factory.call_args.kwargs['base_url'] == 'https://generativelanguage.googleapis.com/v1beta/openai/'
    _, model = providers.create_client('summary')
    assert model == 'openai/gpt-oss-20b'
    assert factory.call_args.kwargs['api_key'] == 'fake-groq'
    monkeypatch.setenv('TRANSLATION_MODEL', 'custom-gemini')
    assert providers.create_client('translation')[1] == 'custom-gemini'


def test_missing_gemini_key_does_not_use_groq(monkeypatch):
    monkeypatch.setenv('TRANSLATION_PROVIDER', 'gemini')
    monkeypatch.setenv('GROQ_API_KEY', 'fake')
    with pytest.raises(ValueError, match='GEMINI_API_KEY'):
        providers.create_client('translation')


@pytest.mark.parametrize('function,args,task', [
    (processing.translate_title, ('headline',), 'translation'),
    (processing.translate_ml_to_en, ('article',), 'translation'),
    (processing.summarize_en, ('title', 'English article'), 'summary'),
])
def test_processing_routes_task(monkeypatch, function, args, task):
    generate = Mock(return_value='result')
    monkeypatch.setattr(processing, 'generate_text', generate)
    assert function(*args) == 'result'
    assert generate.call_args.kwargs['task'] == task


def test_gpt_oss_uses_low_reasoning_effort(monkeypatch):
    client=Mock()
    client.chat.completions.create.return_value=Mock(choices=[Mock(finish_reason='stop',message=Mock(content='Summary'))])
    monkeypatch.setattr(providers,'create_client',lambda task=None:(client,'openai/gpt-oss-20b'))
    assert providers.generate_text('Summarise','Article',task='summary')=='Summary'
    assert client.chat.completions.create.call_args.kwargs['reasoning_effort']=='low'
