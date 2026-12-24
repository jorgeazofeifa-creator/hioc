import asyncio
import ast
import tempfile
import copy
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from test_pe74_bounded_prepare import load
from test_pe7_ha import bridge

r=load('pe74_ha_yaml_fix_fixture','tools/pe74_ha_yaml_fix.py')

class AnnotatedDict(dict):pass
class AnnotatedList(list):pass
class AnnotatedStr(str):pass

def annotated(v):
    if isinstance(v,dict):return AnnotatedDict({AnnotatedStr(k):annotated(x) for k,x in v.items()})
    if isinstance(v,list):return AnnotatedList(annotated(x) for x in v)
    if isinstance(v,str):return AnnotatedStr(v)
    return v

class TestYamlFix(unittest.IsolatedAsyncioTestCase):
    def test_exact_candidate_and_original(self):
        path=Path(__file__).resolve().parents[1]/r.SOURCE
        new=path.read_bytes();old=new.replace(r.REPLACEMENT,r.MARKER)
        self.assertEqual(r.sha(old),r.OLD)
        self.assertEqual(r.candidate(old),new)
        compile(r.CORE_HELPER,'native-helper','exec')
        with self.assertRaises(r.Stop):r.candidate(old+b'\n')
    async def test_original_skips_annotated_and_candidate_registers_only_operator_services(self):
        new=(Path(__file__).resolve().parents[1]/r.SOURCE).read_bytes()
        old=types.ModuleType('original_bridge')
        exec(compile(new.replace(r.REPLACEMENT,r.MARKER),'original','exec'),old.__dict__)
        plain={'operator':{'enabled':True,'operator_allowlist':['a']},'notifications':{'enabled':False},'observations':{'enabled':False}}
        data=annotated(plain)
        def module(name,**fields):m=types.ModuleType(name);m.__dict__.update(fields);return m
        support=object()
        modules={'voluptuous':module('voluptuous',Schema=lambda *a,**k:object(),PREVENT_EXTRA=0),
                 'homeassistant.components.websocket_api.connection':module('connection',current_connection=object()),
                 'homeassistant.core':module('core',SupportsResponse=types.SimpleNamespace(ONLY=support)),
                 'homeassistant.exceptions':module('exceptions',HomeAssistantError=ValueError)}
        class Hass:
            def __init__(self):
                self.rows=[];self.client_settings=[]
                self.services=types.SimpleNamespace(async_register=lambda domain,service,handler,**k:self.rows.append((domain,service,k['supports_response'])))
            async def async_add_executor_job(self,fn,settings):
                self.client_settings.append(settings);return fn(settings)
        h=Hass()
        with patch.dict(sys.modules,modules):
            self.assertTrue(await old.async_setup(h,{'hioc_operator':data}))
            self.assertFalse(h.rows);self.assertFalse(h.client_settings)
            with patch.object(bridge,'Client',lambda s:object()):
                self.assertTrue(await bridge.async_setup(h,{'hioc_operator':data}))
                self.assertEqual({x[1] for x in h.rows},r.SERVICES)
                self.assertTrue(all(x[0]=='hioc_operator' and x[2] is support for x in h.rows))
                self.assertEqual(h.client_settings,[plain['operator']])
                self.assertIs(type(h.client_settings[0]),dict)
                self.assertIs(type(h.client_settings[0]['operator_allowlist']),list)
                self.assertIs(type(h.client_settings[0]['operator_allowlist'][0]),str)
                self.assertIs(type(data),AnnotatedDict)
                disabled=copy.deepcopy(data);disabled['operator']['enabled']=False
                j=Hass();self.assertTrue(await bridge.async_setup(j,{'hioc_operator':disabled}))
                self.assertEqual(j.rows,[]);self.assertEqual(j.client_settings,[])
    def test_normalizer_rejects_non_json_keys_and_values_no_wire_relaxation(self):
        for invalid in ({1:'invalid'}, {'value':object()}, {'value':(1,2)}):
            with self.assertRaises(bridge.BridgeError):bridge.normalize_ha_yaml(invalid)
        with self.assertRaises(bridge.BridgeError):bridge.validate_payload('get',AnnotatedDict(asset_id='dev_1234567890abcdef'))
    async def test_native_config_platform_fixture_matches_closed_loader_contract(self):
        # Compile the actual fixture from the embedded native runner, not a duplicate.
        tree=ast.parse(r.CORE_HELPER)
        node=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='Integration')
        fixture=ast.Module(body=[node],type_ignores=[])
        with tempfile.TemporaryDirectory() as folder:
            source=Path(folder)/'__init__.py'
            source.write_text('fixture')
            ns={'source':source,'need':lambda ok:None if ok else (_ for _ in ()).throw(ValueError('constraint'))}
            exec(compile(fixture,'native_fixture','exec'),ns)
            mod=types.ModuleType('fixture')
            integration=ns['Integration'](mod)
            self.assertIs(await integration.async_get_component(),mod)
            self.assertFalse(integration.platforms_exists(('config',)))
            with self.assertRaises(ModuleNotFoundError) as caught:
                await integration.async_get_platform('config')
            self.assertEqual(caught.exception.name,'custom_components.hioc_operator.config')
            with self.assertRaises(ValueError):integration.platforms_exists(('unverified',))
            (source.parent/'config.py').write_text('present')
            with self.assertRaises(ValueError):ns['Integration'](mod)

    def test_delivery_requires_specific_native_defect_and_no_leaked_activation(self):
        def case(enabled,services,count,sub=True):
            return dict(result='COMPLETED',returned_true=True,configured_enabled=enabled,registered_services=services,client_constructions=count,processed_mapping_subclass=sub)
        v=dict(result='ISOLATED_NATIVE_SETUP_COMPARISON',production_mutated=False,network_attempted=False,blocked_side_effect_attempted=False,live_services_registered=False,
               cases=dict(original=case(True,[],0),candidate=case(True,sorted(r.SERVICES),1),candidate_disabled=case(False,[],0)))
        self.assertTrue(r.qualifies(v))
        for role,change in [('original',{'processed_mapping_subclass':False}),('original',{'registered_services':['get_policy']}),('candidate',{'registered_services':[]}),('candidate_disabled',{'client_constructions':1})]:
            other=copy.deepcopy(v);other['cases'][role].update(change)
            self.assertFalse(r.qualifies(other))
        v['production_mutated']=True;self.assertFalse(r.qualifies(v))
