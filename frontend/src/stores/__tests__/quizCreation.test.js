/**
 * Quiz Creation Store Tests
 * 测试测验创建 Store 的核心功能
 */

import { describe, it, expect, beforeEach, afterEach } from 'vitest'
import { setActivePinia, createPinia } from 'pinia'
import { useQuizCreationStore } from '../quizCreation'

describe('Quiz Creation Store', () => {
  let store

  beforeEach(() => {
    // 创建新的 Pinia 实例
    setActivePinia(createPinia())
    store = useQuizCreationStore()
    
    // 清空 localStorage
    localStorage.clear()
  })

  afterEach(() => {
    localStorage.clear()
  })

  describe('初始状态', () => {
    it('应该有正确的初始值', () => {
      expect(store.currentStep).toBe(1)
      expect(store.quizType).toBe('single')
      expect(store.selectedPoetries).toEqual([])
      expect(store.questionSource).toBe('')
      expect(store.questions).toEqual([])
      expect(store.isDraft).toBe(false)
    })

    it('应该有正确的默认配置', () => {
      expect(store.quizConfig.timeLimit).toBe(60)
      expect(store.quizConfig.totalScore).toBe(100)
      expect(store.quizConfig.passScore).toBe(60)
    })
  })

  describe('测验类型管理', () => {
    it('应该能设置测验类型', () => {
      store.setQuizType('comprehensive')
      expect(store.quizType).toBe('comprehensive')
      expect(store.isComprehensive).toBe(true)
      expect(store.isSinglePoetry).toBe(false)
    })

    it('切换类型时应该清空诗词', () => {
      store.addPoetry({ id: '1', title: '静夜思' })
      expect(store.selectedPoetries.length).toBe(1)
      
      store.setQuizType('comprehensive')
      expect(store.selectedPoetries.length).toBe(0)
    })
  })

  describe('诗词管理', () => {
    it('单首模式下添加诗词应该替换', () => {
      store.setQuizType('single')
      store.addPoetry({ id: '1', title: '静夜思' })
      store.addPoetry({ id: '2', title: '春晓' })
      
      expect(store.selectedPoetries.length).toBe(1)
      expect(store.selectedPoetries[0].id).toBe('2')
    })

    it('综合模式下添加诗词应该追加', () => {
      store.setQuizType('comprehensive')
      store.addPoetry({ id: '1', title: '静夜思' })
      store.addPoetry({ id: '2', title: '春晓' })
      
      expect(store.selectedPoetries.length).toBe(2)
    })

    it('不应该添加重复的诗词', () => {
      store.setQuizType('comprehensive')
      store.addPoetry({ id: '1', title: '静夜思' })
      store.addPoetry({ id: '1', title: '静夜思' })
      
      expect(store.selectedPoetries.length).toBe(1)
    })

    it('移除诗词时应该删除相关题目', () => {
      store.addPoetry({ id: '1', title: '静夜思' })
      store.addQuestion({
        poetry_id: '1',
        content: '题目1',
        score: 5
      })
      
      expect(store.questions.length).toBe(1)
      
      store.removePoetry('1')
      expect(store.selectedPoetries.length).toBe(0)
      expect(store.questions.length).toBe(0)
    })
  })

  describe('题目管理', () => {
    it('应该能添加题目', () => {
      const question = {
        question_type: 'choice',
        content: '测试题目',
        score: 5
      }
      
      store.addQuestion(question)
      expect(store.questions.length).toBe(1)
      expect(store.questions[0].order).toBe(0)
    })

    it('应该能批量添加题目', () => {
      const questions = [
        { content: '题目1', score: 5 },
        { content: '题目2', score: 10 }
      ]
      
      store.addQuestions(questions)
      expect(store.questions.length).toBe(2)
      expect(store.questions[0].order).toBe(0)
      expect(store.questions[1].order).toBe(1)
    })

    it('应该能更新题目', () => {
      store.addQuestion({ content: '原题目', score: 5 })
      store.updateQuestion(0, { content: '新题目', score: 10 })
      
      expect(store.questions[0].content).toBe('新题目')
      expect(store.questions[0].score).toBe(10)
    })

    it('应该能删除题目', () => {
      store.addQuestions([
        { content: '题目1', score: 5 },
        { content: '题目2', score: 10 }
      ])
      
      store.removeQuestion(0)
      expect(store.questions.length).toBe(1)
      expect(store.questions[0].content).toBe('题目2')
      expect(store.questions[0].order).toBe(0) // 重新排序
    })

    it('应该能重新排序题目', () => {
      store.addQuestions([
        { id: '1', content: '题目1', score: 5 },
        { id: '2', content: '题目2', score: 10 },
        { id: '3', content: '题目3', score: 15 }
      ])
      
      const newOrder = [
        store.questions[2],
        store.questions[0],
        store.questions[1]
      ]
      
      store.reorderQuestions(newOrder)
      expect(store.questions[0].id).toBe('3')
      expect(store.questions[1].id).toBe('1')
      expect(store.questions[2].id).toBe('2')
      expect(store.questions[0].order).toBe(0)
      expect(store.questions[1].order).toBe(1)
      expect(store.questions[2].order).toBe(2)
    })
  })

  describe('总分计算', () => {
    it('应该自动计算总分', () => {
      store.addQuestions([
        { content: '题目1', score: 5 },
        { content: '题目2', score: 10 },
        { content: '题目3', score: 15 }
      ])
      
      expect(store.calculatedTotalScore).toBe(30)
      expect(store.quizConfig.totalScore).toBe(30)
    })

    it('更新题目分值时应该重新计算总分', () => {
      store.addQuestion({ content: '题目1', score: 5 })
      expect(store.calculatedTotalScore).toBe(5)
      
      store.updateQuestionScore(0, 10)
      expect(store.calculatedTotalScore).toBe(10)
    })

    it('删除题目时应该重新计算总分', () => {
      store.addQuestions([
        { content: '题目1', score: 5 },
        { content: '题目2', score: 10 }
      ])
      expect(store.calculatedTotalScore).toBe(15)
      
      store.removeQuestion(0)
      expect(store.calculatedTotalScore).toBe(10)
    })
  })

  describe('步骤控制', () => {
    it('应该能前往下一步', () => {
      store.setQuizType('single')
      store.nextStep()
      expect(store.currentStep).toBe(2)
    })

    it('应该能返回上一步', () => {
      store.currentStep = 3
      store.previousStep()
      expect(store.currentStep).toBe(2)
    })

    it('应该能跳转到指定步骤', () => {
      store.goToStep(5)
      expect(store.currentStep).toBe(5)
    })

    it('不应该超出步骤范围', () => {
      store.currentStep = 6
      store.nextStep()
      expect(store.currentStep).toBe(6)
      
      store.currentStep = 1
      store.previousStep()
      expect(store.currentStep).toBe(1)
    })
  })

  describe('步骤验证', () => {
    it('步骤1需要选择测验类型', () => {
      expect(store.stepValidation[1]).toBe(true) // 默认有值
      
      store.quizType = ''
      expect(store.stepValidation[1]).toBe(false)
    })

    it('步骤2单首模式需要选择1首诗词', () => {
      store.setQuizType('single')
      expect(store.stepValidation[2]).toBe(false)
      
      store.addPoetry({ id: '1', title: '静夜思' })
      expect(store.stepValidation[2]).toBe(true)
    })

    it('步骤2综合模式需要选择至少2首诗词', () => {
      store.setQuizType('comprehensive')
      expect(store.stepValidation[2]).toBe(false)
      
      store.addPoetry({ id: '1', title: '静夜思' })
      expect(store.stepValidation[2]).toBe(false)
      
      store.addPoetry({ id: '2', title: '春晓' })
      expect(store.stepValidation[2]).toBe(true)
    })

    it('步骤3需要选择题目来源', () => {
      expect(store.stepValidation[3]).toBe(false)
      
      store.setQuestionSource('bank')
      expect(store.stepValidation[3]).toBe(true)
    })

    it('步骤4需要至少有1道题目', () => {
      expect(store.stepValidation[4]).toBe(false)
      
      store.addQuestion({ content: '题目1', score: 5 })
      expect(store.stepValidation[4]).toBe(true)
    })

    it('步骤6需要标题和班级', () => {
      expect(store.stepValidation[6]).toBe(false)
      
      store.setQuizTitle('测验标题')
      expect(store.stepValidation[6]).toBe(false)
      
      store.setClassId(123)
      expect(store.stepValidation[6]).toBe(true)
    })
  })

  describe('数据持久化', () => {
    it('应该能保存草稿到 localStorage', () => {
      store.setQuizType('single')
      store.addPoetry({ id: '1', title: '静夜思' })
      store.saveDraft()
      
      expect(store.isDraft).toBe(true)
      expect(localStorage.getItem('quiz_creation_draft')).toBeTruthy()
    })

    it('应该能从 localStorage 加载草稿', () => {
      store.setQuizType('comprehensive')
      store.addPoetry({ id: '1', title: '静夜思' })
      store.addQuestion({ content: '题目1', score: 5 })
      store.saveDraft()
      
      // 创建新的 store 实例
      const newStore = useQuizCreationStore()
      newStore.reset()
      
      const loaded = newStore.loadDraft()
      expect(loaded).toBe(true)
      expect(newStore.quizType).toBe('comprehensive')
      expect(newStore.selectedPoetries.length).toBe(1)
      expect(newStore.questions.length).toBe(1)
    })

    it('应该能删除草稿', () => {
      store.saveDraft()
      expect(store.hasDraft()).toBe(true)
      
      store.deleteDraft()
      expect(store.hasDraft()).toBe(false)
      expect(store.isDraft).toBe(false)
    })

    it('nextStep 应该自动保存草稿', () => {
      store.setQuizType('single')
      store.nextStep()
      
      expect(store.hasDraft()).toBe(true)
    })
  })

  describe('配置管理', () => {
    it('应该能更新测验配置', () => {
      store.updateQuizConfig({
        title: '测验标题',
        timeLimit: 90,
        passScore: 70
      })
      
      expect(store.quizConfig.title).toBe('测验标题')
      expect(store.quizConfig.timeLimit).toBe(90)
      expect(store.quizConfig.passScore).toBe(70)
    })

    it('应该能单独设置配置项', () => {
      store.setQuizTitle('新标题')
      store.setTimeLimit(120)
      store.setPassScore(80)
      store.setClassId(456)
      
      expect(store.quizConfig.title).toBe('新标题')
      expect(store.quizConfig.timeLimit).toBe(120)
      expect(store.quizConfig.passScore).toBe(80)
      expect(store.quizConfig.classId).toBe(456)
    })
  })

  describe('AI 生成配置', () => {
    it('应该能设置生成配置', () => {
      store.setGenerationConfig({
        choiceCount: 10,
        difficulty: 'hard'
      })
      
      expect(store.generationConfig.choiceCount).toBe(10)
      expect(store.generationConfig.difficulty).toBe('hard')
    })

    it('应该能重置生成配置', () => {
      store.setGenerationConfig({ choiceCount: 10 })
      store.resetGenerationConfig()
      
      expect(store.generationConfig.choiceCount).toBe(5)
      expect(store.generationConfig.difficulty).toBe('medium')
    })
  })

  describe('导出数据', () => {
    it('应该能导出正确格式的测验数据', () => {
      store.setQuizType('single')
      store.addPoetry({ id: 'uuid-1', title: '静夜思' })
      store.addQuestion({
        question_type: 'choice',
        content: '题目1',
        score: 5,
        poetry_id: 'uuid-1'
      })
      store.updateQuizConfig({
        title: '测验标题',
        classId: 123
      })
      
      const data = store.getQuizData()
      
      expect(data.quiz_type).toBe('single')
      expect(data.poetry_ids).toEqual(['uuid-1'])
      expect(data.title).toBe('测验标题')
      expect(data.class_id).toBe(123)
      expect(data.questions.length).toBe(1)
      expect(data.questions[0].question_type).toBe('choice')
    })
  })

  describe('重置功能', () => {
    it('reset 应该清空所有状态', () => {
      store.setQuizType('comprehensive')
      store.addPoetry({ id: '1', title: '静夜思' })
      store.addQuestion({ content: '题目1', score: 5 })
      store.currentStep = 5
      
      store.reset()
      
      expect(store.currentStep).toBe(1)
      expect(store.quizType).toBe('single')
      expect(store.selectedPoetries.length).toBe(0)
      expect(store.questions.length).toBe(0)
    })

    it('completeCreation 应该删除草稿并重置', () => {
      store.saveDraft()
      expect(store.hasDraft()).toBe(true)
      
      store.completeCreation()
      
      expect(store.hasDraft()).toBe(false)
      expect(store.currentStep).toBe(1)
    })
  })
})
