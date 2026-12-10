'use strict';
const assert = require('node:assert/strict');
const {meczupExplicitTaskCommand: command, meczupConversationTaskDraft: draft} =
  require('../sunucu/web/meczup-dialogue.js');

for (const text of [
  'Bunu talimat olarak al',
  'Konuştuğumuz konuyu görev olarak al.',
  'Konuştuklarımızı bir görev olarak hazırla!',
  'Kararlaştırdığımızı göreve dönüştür.',
  'Bu konuşmadan görev çıkar',
  'Üzerinde anlaştığımız konuyu talimata çevir'
]) assert.equal(command(text),true, text);

for (const text of [
  '', 'merhaba', 'biraz konuşalım', 'yeni bir talimatım var',
  'bunu talimat olarak alma', 'bunu göreve dönüştürme',
  'Şiirime "bunu talimat olarak al" cümlesini ekle',
  'Bunu talimat olarak alırsam ne olur?',
  'konuştuğumuz konuyu sonra göreve dönüştürelim'
]) assert.equal(command(text),false,text);

assert.throws(()=>draft([]),/Önce Meczup/);
const turns=[
 {message:'Eşik için sahne sürekliliği düşünelim.',answer:'Önce mekân ve karakter tutarlılığına bakalım.'},
 {message:'Vokal girişinde bağırma istemiyorum.',answer:'Bunu sakin bir giriş olarak planlayalım.'}
];
const copy=draft(turns);
assert.match(copy,/Eşik için sahne sürekliliği/);
assert.match(copy,/bağırma istemiyorum/);
assert.match(copy,/Meczup: Bunu sakin/);
assert.equal(copy.length<=4000,true);
const long=draft(Array.from({length:16},(_,i)=>({message:'k'.repeat(800)+i,answer:'a'.repeat(2000)})));
assert.equal(long.length<=4000,true);
assert.match(long,/15/);
console.log('Meczup explicit in-chat task draft: PASS');
